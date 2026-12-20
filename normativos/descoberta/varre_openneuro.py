"""
varre_openneuro.py — varre TODOS os conjuntos do bucket público s3://openneuro.org e registra, para cada um que tenha
imagens *_T2w.nii[.gz], a geometria real lida do cabeçalho NIfTI (dimensões e voxel), o nº de sujeitos e o sidecar JSON.

Uso: python3 varre_openneuro.py <saida.jsonl> [n_threads]
Só lê listagens e os primeiros ~64 kB de um arquivo por conjunto (cabeçalho); não baixa imagens inteiras.
"""
import concurrent.futures as cf
import json
import re
import struct
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib

B = 'https://s3.amazonaws.com/openneuro.org'
NS = '{http://s3.amazonaws.com/doc/2006-03-01/}'


def get(url, headers=None, timeout=60, tries=4):
    err = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa
            err = e
    raise err


def lista(prefix, delimiter=None, limite=5000):
    keys, prefs, tok = [], [], None
    while True:
        q = {'list-type': '2', 'prefix': prefix, 'max-keys': '1000'}
        if delimiter:
            q['delimiter'] = delimiter
        if tok:
            q['continuation-token'] = tok
        root = ET.fromstring(get(B + '/?' + urllib.parse.urlencode(q)))
        keys += [(c.find(NS + 'Key').text, int(c.find(NS + 'Size').text)) for c in root.findall(NS + 'Contents')]
        prefs += [c.find(NS + 'Prefix').text for c in root.findall(NS + 'CommonPrefixes')]
        tok = root.findtext(NS + 'NextContinuationToken')
        if not tok or len(keys) + len(prefs) >= limite:
            return keys, prefs


def cabecalho(key):
    raw = get(B + '/' + urllib.parse.quote(key), headers={'Range': 'bytes=0-65535'})
    if key.endswith('.gz'):
        raw = zlib.decompressobj(31).decompress(raw, 400)
    le = '<' if struct.unpack('<i', raw[:4])[0] == 348 else '>'
    dim = struct.unpack(le + '8h', raw[40:56])
    pix = struct.unpack(le + '8f', raw[76:108])
    return list(dim[1:4]), [round(float(p), 4) for p in pix[1:4]], int(dim[4]) if dim[0] > 3 else 1


def examina(ds):
    rec = {'ds': ds}
    try:
        keys, prefs = lista(ds + '/', delimiter='/')
        subs = [p for p in prefs if re.match(r'^ds\d+/sub-[^/]+/$', p)]
        rec['n_sub'] = len(subs)
        rec['raiz'] = [k.split('/', 1)[1] for k, _ in keys][:40]
        if not subs:
            return rec
        t2 = []
        for sp in [subs[0], subs[len(subs) // 2], subs[-1]][: min(3, len(subs))]:
            ks, _ = lista(sp, limite=3000)
            t2 += [(k, s) for k, s in ks if re.search(r'_T2w\.nii(\.gz)?$', k)]
            rec.setdefault('tem_T1w', any(re.search(r'_T1w\.nii(\.gz)?$', k) for k, _ in ks))
        rec['n_T2w_amostra'] = len(t2)
        if not t2:
            return rec
        vistos = []
        for k, s in t2[:6]:
            try:
                dims, pix, nvol = cabecalho(k)
            except Exception as e:  # noqa
                vistos.append({'key': k, 'bytes': s, 'erro': str(e)[:80]})
                continue
            item = {'key': k, 'bytes': s, 'dims': dims, 'voxel': pix, 'nvol': nvol}
            try:
                sj = json.loads(get(B + '/' + urllib.parse.quote(re.sub(r'\.nii(\.gz)?$', '.json', k)), tries=1))
                item['json'] = {f: sj.get(f) for f in ('Manufacturer', 'ManufacturersModelName', 'MagneticFieldStrength', 'SeriesDescription',
                                                       'SequenceName', 'ProtocolName', 'MRAcquisitionType', 'RepetitionTime', 'EchoTime',
                                                       'SliceThickness', 'ScanningSequence', 'SequenceVariant', 'PulseSequenceDetails') if f in sj}
            except Exception:  # noqa
                pass
            vistos.append(item)
        rec['T2w'] = vistos
        try:
            dd = json.loads(get(B + '/' + ds + '/dataset_description.json', tries=1))
            rec['nome'] = dd.get('Name')
            rec['licenca'] = dd.get('License')
        except Exception:  # noqa
            pass
    except Exception as e:  # noqa
        rec['erro'] = str(e)[:200]
    return rec


def main():
    out = sys.argv[1]
    nthr = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    _, prefs = lista('', delimiter='/', limite=10 ** 6)
    dss = [p.strip('/') for p in prefs if re.match(r'^ds\d+/$', p)]
    print(len(dss), 'conjuntos', flush=True)
    feitos = 0
    with open(out, 'w') as f, cf.ThreadPoolExecutor(nthr) as ex:
        for rec in ex.map(examina, dss):
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            f.flush()
            feitos += 1
            if feitos % 200 == 0:
                print(feitos, flush=True)


if __name__ == '__main__':
    main()
