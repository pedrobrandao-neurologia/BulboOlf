"""
otimiza_modelos.py — gera cópias dos modelos ONNX do aplicativo otimizadas para CPU (execução em lote).

Duas transformações, ambas sem mudar o que a rede calcula:
  1. Pesos denormais (|w| < 1,18e-38, w != 0) viram 0. Os pesos originais têm ~4–9% de denormais; em CPU x86 cada
     operação com denormal custa ~100x mais. O efeito no resultado é < 1e-30 (saída bit-idêntica nos testes).
  2. Na autoatenção, MatMul(V, Transpose(A)) é reescrito como Transpose(MatMul(A, Transpose(V))) — a mesma soma,
     mas num formato que o ONNX Runtime executa ~200x mais rápido (difere só no arredondamento de ponto flutuante).

Uso: python3 otimiza_modelos.py <pasta models/ do app> <pasta de saída> [--testa]
Os modelos do aplicativo (models/*.onnx) NÃO são alterados.
"""
import glob
import json
import os
import sys
import time

import numpy as np
import onnx
from onnx import helper, numpy_helper

TINY = np.finfo(np.float32).tiny


def zera_denormais(model):
    n = 0

    def limpa(t):
        nonlocal n
        a = numpy_helper.to_array(t)
        if a.dtype != np.float32:
            return None
        mask = (np.abs(a) < TINY) & (a != 0)
        if not mask.any():
            return None
        a = a.copy()
        a[mask] = 0
        n += int(mask.sum())
        return numpy_helper.from_array(a, t.name)

    for init in model.graph.initializer:
        novo = limpa(init)
        if novo is not None:
            init.CopyFrom(novo)
    for node in model.graph.node:
        if node.op_type == 'Constant':
            for at in node.attribute:
                if at.name == 'value':
                    novo = limpa(at.t)
                    if novo is not None:
                        at.t.CopyFrom(novo)
    return n


def reescreve_atencao(model):
    """MatMul(V, Transpose_[0,2,1](Softmax)) -> Transpose_[0,2,1](MatMul(Softmax, Transpose_[0,2,1](V)))."""
    g = model.graph
    produtor = {o: n for n in g.node for o in n.output}
    consumidores = {}
    for n in g.node:
        for i in n.input:
            consumidores.setdefault(i, []).append(n)
    novos, k = [], 0
    for n in g.node:
        if n.op_type == 'MatMul' and n.input[1] in produtor:
            tr = produtor[n.input[1]]
            perm = [list(a.ints) for a in tr.attribute if a.name == 'perm']
            if tr.op_type == 'Transpose' and perm == [[0, 2, 1]] and tr.input[0] in produtor \
                    and produtor[tr.input[0]].op_type == 'Softmax' and len(consumidores[tr.output[0]]) == 1:
                v, att, out = n.input[0], tr.input[0], n.output[0]
                vt, p = f'{n.name}_vt', f'{n.name}_p'
                novos.append(helper.make_node('Transpose', [v], [vt], name=f'{n.name}/vt', perm=[0, 2, 1]))
                novos.append(helper.make_node('MatMul', [att, vt], [p], name=f'{n.name}/att_v'))
                novos.append(helper.make_node('Transpose', [p], [out], name=f'{n.name}/saida', perm=[0, 2, 1]))
                tr.op_type = '__remover__'
                k += 1
                continue
        novos.append(n)
    novos = [n for n in novos if n.op_type != '__remover__']
    del g.node[:]
    g.node.extend(novos)
    return k


def main():
    src, dst = sys.argv[1], sys.argv[2]
    testa = '--testa' in sys.argv
    os.makedirs(dst, exist_ok=True)
    rel = []
    for p in sorted(glob.glob(os.path.join(src, '*.onnx'))):
        nome = os.path.basename(p)
        m = onnx.load(p)
        nd = zera_denormais(m)
        na = reescreve_atencao(m)
        onnx.checker.check_model(m)
        onnx.save(m, os.path.join(dst, nome))
        rec = dict(modelo=nome, denormais_zerados=nd, matmul_atencao_reescritos=na)
        if testa:
            import onnxruntime as ort
            S = 192 if '_FastSurferCNN_' in nome and 'Att' not in nome else 96
            rs = np.random.RandomState(0)
            x = rs.rand(2, 3, S, S).astype('float32')
            x[:, :, : S // 6] = 0  # fundo constante, como numa imagem real
            so = ort.SessionOptions()
            so.intra_op_num_threads = 4
            y0 = ort.InferenceSession(p, so, providers=['CPUExecutionProvider']).run(None, {'input': x})[0]
            s1 = ort.InferenceSession(os.path.join(dst, nome), so, providers=['CPUExecutionProvider'])
            s1.run(None, {'input': x[:1]})
            t = time.time()
            y1 = s1.run(None, {'input': x})[0]
            rec.update(seg_por_fatia=round((time.time() - t) / 2, 3), max_dif_logit=float(np.abs(y1 - y0).max()),
                       concordancia_argmax=float((y1.argmax(1) == y0.argmax(1)).mean()))
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        rel.append(rec)
    json.dump(rel, open(os.path.join(dst, 'otimizacao.json'), 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
