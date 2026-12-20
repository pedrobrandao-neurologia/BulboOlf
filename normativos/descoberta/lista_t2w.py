"""
lista_t2w.py — lista todas as imagens *_T2w.nii[.gz] de um conjunto do OpenNeuro (bucket público S3), uma linha por arquivo.
Uso: python3 lista_t2w.py ds00XXXX [saida.csv]
Colunas: key, bytes, sub, ses, run, outras_entidades
"""
import csv
import re
import sys

from varre_openneuro import B, NS, ET, get, urllib  # noqa: F401


def lista_tudo(ds):
    tok, out = None, []
    while True:
        q = {'list-type': '2', 'prefix': ds + '/sub-', 'max-keys': '1000'}
        if tok:
            q['continuation-token'] = tok
        root = ET.fromstring(get(B + '/?' + urllib.parse.urlencode(q)))
        for c in root.findall(NS + 'Contents'):
            k = c.find(NS + 'Key').text
            if re.search(r'_T2w\.nii(\.gz)?$', k):
                out.append((k, int(c.find(NS + 'Size').text)))
        tok = root.findtext(NS + 'NextContinuationToken')
        if not tok:
            return out


def main():
    ds = sys.argv[1]
    rows = []
    for k, s in lista_tudo(ds):
        nome = k.split('/')[-1]
        ent = dict(p.split('-', 1) for p in nome.split('_')[:-1] if '-' in p)
        rows.append(dict(key=k, bytes=s, sub=ent.pop('sub', ''), ses=ent.pop('ses', ''), run=ent.pop('run', ''),
                         outras_entidades=';'.join(f'{a}-{b}' for a, b in ent.items())))
    w = csv.DictWriter(open(sys.argv[2], 'w', newline='') if len(sys.argv) > 2 else sys.stdout,
                       fieldnames=['key', 'bytes', 'sub', 'ses', 'run', 'outras_entidades'])
    w.writeheader()
    w.writerows(rows)
    print(f'{ds}: {len(rows)} arquivos T2w, {len(set(r["sub"] for r in rows))} sujeitos', file=sys.stderr)


if __name__ == '__main__':
    main()
