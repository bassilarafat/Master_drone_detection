"""Compare two independent final decision CSVs against the same blind manifest."""
import argparse,csv,json,hashlib
from pathlib import Path
from collections import Counter
from datetime import datetime
LABELS=['same_scene','related_scene','different_scene','uncertain']
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('review_a',type=Path);p.add_argument('review_b',type=Path);p.add_argument('--out',type=Path,default=Path('agreement_output'));a=p.parse_args()
    manifest=read(a.manifest);ids=[r['pair_id'] for r in manifest];valid=set(ids);digest=hashlib.sha256(a.manifest.read_bytes()).hexdigest()
    if not ids or len(valid)!=len(ids):p.error('Invalid or duplicate manifest IDs')
    def load(path):
        data=read(path);reviews=set();result={}
        for r in data:
            i=r['pair_id'];reviews.add(r['reviewer'])
            if r['manifest_sha256']!=digest or i not in valid or i in result or r['decision'] not in LABELS:p.error(f'Invalid, duplicate or mismatching row in {path}: {i}')
            datetime.fromisoformat(r['timestamp_utc'].replace('Z','+00:00'));result[i]=r
        if len(reviews)!=1 or not next(iter(reviews), ''):p.error('Expected exactly one reviewer per nonempty CSV: '+str(path))
        return next(iter(reviews)),result
    ra,A=load(a.review_a);rb,B=load(a.review_b)
    if ra==rb:p.error('Reviewer IDs must differ')
    matched=[i for i in ids if i in A and i in B];n=len(matched);M=Counter((A[i]['decision'],B[i]['decision']) for i in matched)
    po=sum(M[x,x] for x in LABELS)/n if n else None
    pe=sum(sum(M[x,y] for y in LABELS)*sum(M[y,x] for y in LABELS) for x in LABELS)/n**2 if n else None
    k=(po-pe)/(1-pe) if n and pe!=1 else None
    report={'manifest_sha256':digest,'reviewers':[ra,rb],'total_pairs':len(ids),'reviewed_A':len(A),'reviewed_B':len(B),'matched_pairs':n,'complete_both':n==len(ids),'agreements':sum(M[x,x] for x in LABELS),'disagreements':sum(M[x,y] for x in LABELS for y in LABELS if x!=y),'percent_agreement':100*po if n else None,'cohens_kappa_unweighted':k,'labels':LABELS,'confusion_matrix_rows_A_cols_B':[[M[x,y] for y in LABELS] for x in LABELS],'limitations':'Descriptive agreement on matched pairs only. Uncertain is a nominal category. Kappa undefined when expected agreement is 1 or no overlap. Agreement is not accuracy or proof of absent leakage. No automatic resolution.'}
    a.out.mkdir(exist_ok=False,parents=True)
    (a.out/'agreement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with (a.out/'pair_review_status.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['pair_id','review_A','review_B','status','final_human_adjudication'])
        for i in ids:
            x=A.get(i,{}).get('decision','');y=B.get(i,{}).get('decision','');status='missing' if not x or not y else ('agreement' if x==y else 'disagreement');w.writerow([i,x,y,status,''])
    print(json.dumps(report,indent=2));print('Saved:',a.out)
if __name__=='__main__':main()
