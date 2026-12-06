"""Create blind copies from an author-selected CSV; never changes the source data."""
import argparse,csv,hashlib,random,shutil
from pathlib import Path

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pairs',type=Path); p.add_argument('output',type=Path)
    p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--a-col',default='image_a');p.add_argument('--b-col',default='image_b');p.add_argument('--id-col',default='pair_id');p.add_argument('--seed',type=int,default=20261204)
    args=p.parse_args();out=args.output.resolve(); private=out.with_name(out.name+'_PRIVATE_mapping.csv')
    if out.exists() or private.exists(): p.error('Output or private mapping exists; choose a new name.')
    with args.pairs.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);required={args.a_col,args.b_col,args.id_col}
        if not required.issubset(r.fieldnames or []):p.error('Required CSV columns: '+str(required))
        rows=list(r)
    if not rows:p.error('No pairs')
    ids=set();source=[];seen=set()
    for row in rows:
        i=row[args.id_col].strip();a,b=[(args.root/Path(row[c])).resolve() for c in (args.a_col,args.b_col)]
        if not i or i in ids:p.error('Empty or duplicate source pair ID: '+i)
        if a==b:p.error('Same source path for pair '+i)
        k=tuple(sorted(map(str,(a,b))))
        if k in seen:p.error('Duplicate unordered image pair: '+i)
        for path in [a,b]:
            if not path.is_file() or path.suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.bmp','.gif'}:p.error('Missing/unsupported image: '+str(path))
        ids.add(i);seen.add(k);source.append((i,a,b))
    random.Random(args.seed).shuffle(source);out.mkdir(parents=True);(out/'images').mkdir();manifest=[];mapping=[]
    try:
        for n,(i,a,b) in enumerate(source,1):
            bid=f'P{n:06d}';pa=f'images/{bid}_a{a.suffix.lower()}';pb=f'images/{bid}_b{b.suffix.lower()}'
            for src,dst in [(a,pa),(b,pb)]:shutil.copyfile(src,out/dst)
            manifest.append([bid,pa,pb,sha(out/pa),sha(out/pb)]);mapping.append([bid,i,str(a),str(b),args.seed])
        for path,header,data in [(out/'manifest.csv',['pair_id','image_a','image_b','sha256_a','sha256_b'],manifest),(private,['blind_pair_id','source_pair_id','source_image_a','source_image_b','shuffle_seed'],mapping)]:
            with path.open('x',encoding='utf-8',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(data)
        print(f'Pairs: {len(manifest)}\nShare only: {out}\nKeep private: {private}\nManifest SHA-256: {sha(out/"manifest.csv")}')
    except Exception:
        print('Incomplete output: inspect and discard it before reuse. Original data unchanged.');raise
if __name__=='__main__':main()
