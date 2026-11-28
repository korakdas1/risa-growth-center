from pathlib import Path
import json
import pandas as pd
import openpyxl
ROOT=Path(__file__).resolve().parents[1]
KEYS={'Event':'event_name','Targets':'effective_at','Campaigns':'campaign_id','Daily Marketing':'activity_id','People':'person_id','Interest and Engagement':'interaction_id','Registrations':'registration_id','Registration History':'history_id','Check-ins':'event_id','Brands':'brand_id','Sponsor contacts':'contact_id','Sponsor campaigns':'sponsor_campaign_id','Sponsor interactions':'interaction_id','Brand qualification':'history_id','Partner opportunities':'opportunity_id','Opportunity history':'history_id','Sponsor activations':'activation_id'}

def read(name):
 wb=openpyxl.load_workbook(ROOT/'dataset'/f'{name} Dataset.xlsx',read_only=True,data_only=True)
 tables={};counts={}
 for sheet in wb:
  rows=[r for r in sheet.values if any(x is not None for x in r)]
  d=pd.DataFrame(rows[1:],columns=rows[0])
  if sheet.title in KEYS:
   key=KEYS[sheet.title]
   assert d[key].notna().all(),(name,sheet.title,'null key')
   conflict=d.drop_duplicates().groupby(key).size()
   assert (conflict<=1).all(),(name,sheet.title,'conflicting duplicate IDs')
   clean=d.drop_duplicates(key)
   tables[sheet.title]=clean
  else: clean=d.drop_duplicates()
  counts[sheet.title]={'raw':len(d),'deduped':len(clean),'removed':len(d)-len(clean)}
 return tables,counts

def snapshot(d,t,key,cutoff):
 return d[pd.to_datetime(d[t])<=pd.Timestamp(cutoff)].sort_values(t).drop_duplicates(key,keep='last')

def output(label,obj):print(label,json.dumps(obj,default=str,indent=2))
A,ac=read('Attendee');B,bc=read('Sponsor')
output('COUNTS',{'A':ac,'B':bc})
output('TOTALS',{'A_data':sum(ac[s]['deduped'] for s in A),'B_data':sum(bc[s]['deduped'] for s in B)})
cut='2025-04-20 23:59:59'
people=A['People']; check=A['Check-ins'].merge(people[['person_id','person_type']],on='person_id',validate='many_to_one'); reg=A['Registrations'].merge(people[['person_id','person_type']],on='person_id',validate='many_to_one')
valid=check[(check.result=='admitted')&(check.verification=='verified')&(check.person_type=='external')]
output('A_headline',{'person_types':people.person_type.value_counts().to_dict(),'checkin_result_verification':check.groupby(['result','verification','person_type']).size().to_dict().__str__(),'admitted_events':len(check[check.result=='admitted']),'admitted_unique_people':check[check.result=='admitted'].person_id.nunique(),'verified_external_events':len(valid),'verified_external_people':valid.person_id.nunique(),'verified_external_no_registration':valid[valid.registration_id.isna()].person_id.nunique(),'registered_external_people':reg[reg.person_type=='external'].person_id.nunique(),'registered_external_rows':len(reg[reg.person_type=='external']),'registered_external_attended':reg.loc[(reg.person_type=='external')&reg.person_id.isin(valid.person_id),'person_id'].nunique(),'latest_targets':A['Targets'].sort_values('effective_at').iloc[-1].to_dict(),'marketing_spend':A['Daily Marketing'].marketing_spend_inr.sum(),'marketing_by_campaign':A['Daily Marketing'].groupby('campaign_id').marketing_spend_inr.sum().to_dict(),'negative_spend_rows':len(A['Daily Marketing'][A['Daily Marketing'].marketing_spend_inr<0])})
output('A_dates',{s:{c:[str(d[c].min()),str(d[c].max())] for c in ['activity_date','occurred_at','registered_at','effective_at'] if c in d} for s,d in A.items()})
for cutoff in ['2025-04-11 23:59:59','2025-04-12 09:59:59','2025-04-13 20:00:00',cut]:
 h=snapshot(B['Opportunity history'],'effective_at','opportunity_id',cutoff).merge(B['Partner opportunities'][['opportunity_id','support_type','brand_id','sponsor_campaign_id']],on=['opportunity_id','brand_id'],validate='one_to_one')
 won=h[h.stage=='partner_confirmed']
 q=snapshot(B['Brand qualification'],'effective_at','brand_id',cutoff)
 output('B_snapshot',{'cutoff':cutoff,'opportunities':len(h),'stages':h.stage.value_counts().to_dict(),'confirmed_count':len(won),'confirmed_brands':won.brand_id.nunique(),'confirmed_value':won.confirmed_value_inr.sum(),'by_support':won.groupby('support_type').agg(count=('opportunity_id','size'),value=('confirmed_value_inr','sum')).to_dict(),'qualified_brands':len(q[q.qualification_status=='qualified']),'targets':B['Targets'].sort_values('effective_at').iloc[-1].to_dict()})
output('B_detail',{'opportunity_brands':B['Partner opportunities'].brand_id.nunique(),'support_type':B['Partner opportunities'].support_type.value_counts().to_dict(),'interaction_events':B['Sponsor interactions'].event_type.value_counts().to_dict(),'interaction_attempts':B['Sponsor interactions'].attempt_id.nunique(),'contacted_brands':B['Sponsor interactions'].brand_id.nunique(),'interaction_contacts':B['Sponsor interactions'].contact_id.nunique(),'responding_brands':B['Sponsor interactions'][B['Sponsor interactions'].event_type=='replied'].brand_id.nunique(),'campaigns':B['Sponsor campaigns'].to_dict('records'),'activations':B['Sponsor activations'].to_dict('records')})
# Validate all factual totals saved as reviewable audit evidence.
(ROOT/'debate'/'row-counts.json').write_text(json.dumps({'A':ac,'B':bc},indent=2))
