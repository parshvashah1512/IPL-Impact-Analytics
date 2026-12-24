import json,zipfile,re,collections,sys
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
OUT=Path(__file__).parent
teams={'Royal Challengers Bangalore':'RCB','Royal Challengers Bengaluru':'RCB','Rajasthan Royals':'RR','Mumbai Indians':'MI','Chennai Super Kings':'CSK','Kolkata Knight Riders':'KKR','Kings XI Punjab':'PBKS','Punjab Kings':'PBKS','Delhi Daredevils':'DC','Delhi Capitals':'DC','Deccan Chargers':'DEC','Sunrisers Hyderabad':'SRH','Pune Warriors':'PWI','Kochi Tuskers Kerala':'KTK','Gujarat Lions':'GL','Rising Pune Supergiant':'RPS','Rising Pune Supergiants':'RPS','Gujarat Titans':'GT','Lucknow Super Giants':'LSG'}
reg=pd.read_csv(ROOT/'people.csv',dtype=str)
ids={r.identifier:int(next(r[k] for k in ['key_cricinfo','key_cricinfo_2','key_cricinfo_3'] if pd.notna(r[k]))) for _,r in reg.iterrows() if any(pd.notna(r[k]) for k in ['key_cricinfo','key_cricinfo_2','key_cricinfo_3'])}
smart=[]
with zipfile.ZipFile(ROOT/'IPL_Smart_Stats_2008_2026.zip') as z:
 for f in z.namelist():
  if not f.endswith('.json'):continue
  year=int(re.search(r'ipl_(\d+)',f)[1]); data=json.loads(z.read(f))
  for p in data['playersStats']:
   t=p['team']; player=p['player']; smart.append(dict(Season=year,ID=player['objectId'],Player=player['longName'],Team=teams.get(t['longName'],t['abbreviation']),Role=', '.join(player.get('playingRoles') or []),**{k:p.get(k) for k in ['matches','runs','wickets','battedInnings','bowledInnings','smartRuns','smartWickets','battingImpact','bowlingImpact','totalImpact']}))
s=pd.DataFrame(smart); known=set(s.ID);
for _,r in reg.iterrows():
 candidates=[int(r[k]) for k in ['key_cricinfo','key_cricinfo_2','key_cricinfo_3'] if pd.notna(r[k])]; matches=[k for k in candidates if k in known];
 if len(matches)==1: ids[r.identifier]=matches[0]
print('smart',len(s),s.ID.nunique(),s.Team.unique()); print('duplicates',s.duplicated(['Season','ID','Team']).sum())
# Match-level conventional stats, excluding super overs. Source dates identify IPL calendar season.
rows=[]; appearances=[]; missing=collections.Counter()
with zipfile.ZipFile(ROOT/'ipl_json.zip') as z:
 for f in z.namelist():
  if not f.endswith('.json'):continue
  if Path(f).stem=='1473495':continue # Official IPL expunged this abandoned/replayed match
  d=json.loads(z.read(f)); info=d['info']; year=int(info['dates'][0][:4]); registry=info['registry']['people']; match=Path(f).stem; stage=info.get('event',{}).get('stage','League');
  if any(inn.get('overs') for inn in d['innings'] if not inn.get('super_over')):
   for team,names in info['players'].items():
    for name in names:
     pid=ids.get(registry.get(name))
     if pid is not None: appearances.append(dict(Season=year,ID=pid,Team=teams[team],Match=match,Date=info['dates'][0],Venue=info['venue'],Opposition=teams[next(t for t in info['teams'] if t!=team)],Stage=stage))
  for i,inn in enumerate(d['innings']):
   if inn.get('super_over'):continue
   bat=teams[inn['team']]; bowl=teams[next(t for t in info['teams'] if t!=inn['team'])]; bstats={}; wstats={};
   def batter(n):return bstats.setdefault(n,collections.Counter())
   def bowler(n):return wstats.setdefault(n,collections.Counter())
   for o in inn['overs']:
    overstats=collections.defaultdict(collections.Counter)
    for delivery in o['deliveries']:
     a=delivery['batter']; ns=delivery['non_striker']; b=delivery['bowler']; ex=delivery.get('extras',{}); runs=delivery['runs']; r=runs['batter']; total=runs['total']; wide=ex.get('wides',0); nb=ex.get('noballs',0); legal=not(wide or nb); x=batter(a); batter(ns); y=bowler(b); charged=r+wide+nb
     x['Runs']+=r; x['Balls Faced']+=not bool(wide); x['Batting Dots']+=not wide and r==0; x['4s']+=r==4 and not runs.get('non_boundary',False); x['6s']+=r==6 and not runs.get('non_boundary',False)
     y['Balls Bowled']+=legal; y['Runs Conceded']+=charged; y['Bowling Dots']+=legal and total==0; y['4s Conceded']+=r==4 and not runs.get('non_boundary',False); y['6s Conceded']+=r==6 and not runs.get('non_boundary',False); y['Wides']+=wide; y['No Balls']+=nb; overstats[b]['balls']+=legal; overstats[b]['runs']+=charged
     for w in delivery.get('wickets',[]):
      if w['kind']!='retired hurt':batter(w['player_out'])['Dismissals']+=1
      if w['kind'] in ('caught','bowled','lbw','caught and bowled','stumped','hit wicket'):y['Wickets']+=1
    for b,v in overstats.items():
     if v['balls']==6 and v['runs']==0:bowler(b)['Maidens']+=1
   for side,stats,team,opp in [('bat',bstats,bat,bowl),('bowl',wstats,bowl,bat)]:
    for name,v in stats.items():
     uid=registry.get(name); pid=ids.get(uid)
     if pid is None:missing[name]+=1;continue
     if side=='bat':
      r=v['Runs']; v.update({'Batting Innings':1,'Not Outs':1-v['Dismissals'],'100s':int(r>=100),'50s':int(50<=r<100),'Ducks':int(r==0 and v['Dismissals']>0),'HS':r})
     else:
      w=v['Wickets'];v.update({'Bowling Innings':1,'3W':int(w==3),'4W':int(w==4),'5W':int(w>=5),'BBI W':w,'BBI R':v['Runs Conceded']})
     rows.append(dict(Season=year,ID=pid,Team=team,Match=match,Date=info['dates'][0],Venue=info['venue'],Opposition=opp,Stage=stage,Innings=i+1,**v))
pd.DataFrame(appearances).drop_duplicates().to_csv(OUT/'appearances.csv.gz',index=False,compression='gzip')
print('unmapped',missing)
m=pd.DataFrame(rows); keys=['Season','ID','Team']; meta=keys+['Match','Date','Venue','Opposition','Stage','Innings']; numeric=[c for c in m if c not in meta]; m[numeric]=m[numeric].fillna(0).astype(int); m.to_csv(OUT/'match_stats.csv.gz',index=False,compression='gzip')
# Keep count statistics additive; highest score and best bowling aggregate separately.
add=[c for c in numeric if c not in ['HS','BBI W','BBI R']]; a=m.groupby(keys)[add].sum(); a['HS']=m.groupby(keys).HS.max(); best=m[m['Bowling Innings']>0].sort_values(['BBI W','BBI R'],ascending=[False,True]).drop_duplicates(keys).set_index(keys); a=a.join(best[['BBI W','BBI R']]); a=a.reset_index(); merged=s.merge(a,on=keys,how='left',indicator=True); print('matched',merged._merge.value_counts());
for left,right in [('runs','Runs'),('wickets','Wickets'),('battedInnings','Batting Innings'),('bowledInnings','Bowling Innings')]:
 diff=merged[merged[left].fillna(0)!=merged[right].fillna(0)]; print(left,'diff',len(diff), 'abs', (merged[left].fillna(0)-merged[right].fillna(0)).abs().sum()); print(diff[['Season','Player','Team',left,right]].head(12).to_string(index=False))
inactive=(merged._merge=='left_only') & (merged.battedInnings.fillna(0)==0) & (merged.bowledInnings.fillna(0)==0); merged.loc[inactive,add+['HS']]=0
merged['Conventional coverage']=np.where((merged._merge=='both')|inactive,np.where((merged.runs.fillna(0)==merged.Runs.fillna(0))&(merged.wickets.fillna(0)==merged.Wickets.fillna(0))&(merged.battedInnings.fillna(0)==merged['Batting Innings'].fillna(0))&(merged.bowledInnings.fillna(0)==merged['Bowling Innings'].fillna(0)),'Matched totals','Source discrepancy'),'No matched balls');
merged['Audit note']=''
for (yr,name),note in {(2026,'Rashid Khan'):'Official IPL confirms 21 wickets (API export: 20). Conventional figures retained.',(2026,'Suryakumar Yadav'):'Official IPL confirms 270 runs (API export: 269). Conventional figures retained.',(2016,'Saurabh Tiwary'):'API reports 8 innings; Cricsheet records 7 with 170 runs and 7 dismissals. Eighth innings not established.'}.items():
 merged.loc[(merged.Season==yr)&(merged.Player==name),'Audit note']=note
merged.drop(columns='_merge').to_csv(OUT/'season_stats.csv',index=False); print(merged['Conventional coverage'].value_counts()); print('match only',len(a.merge(s[keys],on=keys,how='left',indicator=True).query('_merge=="left_only"')))
