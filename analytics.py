from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).parent
SUM_COLS=['matches','runs','wickets','battedInnings','bowledInnings','smartRuns','smartWickets','battingImpact','bowlingImpact','totalImpact','Runs','Balls Faced','Batting Dots','4s','6s','Dismissals','Batting Innings','Not Outs','100s','50s','Ducks','Balls Bowled','Runs Conceded','Bowling Dots','4s Conceded','6s Conceded','Wides','No Balls','Wickets','Bowling Innings','3W','4W','5W','Maidens']
RENAME={'matches':'Matches','runs':'ESPN Runs','wickets':'ESPN Wickets','battedInnings':'ESPN Batting Innings','bowledInnings':'ESPN Bowling Innings','smartRuns':'Smart Runs','smartWickets':'Smart Wickets','battingImpact':'Batting Impact','bowlingImpact':'Bowling Impact','totalImpact':'Total Impact'}
BAT=['Player','Team','Season','Matches','Batting Innings','Runs','Balls Faced','Not Outs','Dismissals','Average','Strike Rate','HS','100s','50s','Ducks','4s','6s','Batting Dots','Dot Ball %','Boundary %','Balls per Boundary','Balls per Dismissal','Smart Runs','Smart Runs/Actual Runs','Batting Impact','Batting Impact/Match','Batting Impact/Innings','Batting Impact/Ball','ESPN Runs','ESPN Batting Innings','Source discrepancies']
BOWL=['Player','Team','Season','Matches','Bowling Innings','Overs','Balls Bowled','Runs Conceded','Wickets','Bowling Average','Bowling SR','Economy','BBI','3W','4W','5W','Maidens','Bowling Dots','Bowling Dot %','Bowling Boundary %','4s Conceded','6s Conceded','Wides','No Balls','Smart Wickets','Smart Wickets/Actual Wickets','Bowling Impact','Bowling Impact/Match','Bowling Impact/Innings','Bowling Impact/Over','ESPN Wickets','ESPN Bowling Innings','Source discrepancies']
OVERALL=['Player','Team','Season','Matches','Batting Innings','Bowling Innings','Runs','Wickets','Average','Strike Rate','Bowling Average','Bowling SR','Economy','100s','50s','Smart Runs','Smart Wickets','Batting Impact','Bowling Impact','Total Impact','Batting Impact/Match','Bowling Impact/Match','Total Impact/Match','Batting Impact/Innings','Bowling Impact/Innings','Source discrepancies']
def load():return pd.read_csv(ROOT/'season_stats.csv')
def div(a,b):return a.div(b.replace(0,np.nan))
def aggregate(d,by_season=False):
    keys=['ID']+(['Season'] if by_season else [])
    if d.empty:return pd.DataFrame({c:pd.Series(dtype='object' if c in ['Player','Team','Season','HS','BBI','Overs'] else 'float64') for c in dict.fromkeys(BAT+BOWL+OVERALL)})
    g=d.groupby(keys,dropna=False)
    t=g[SUM_COLS].sum(min_count=1)
    t['Player']=g.Player.last();t['Team']=g.Team.agg(lambda s:', '.join(sorted(set(s))))
    if not by_season:t['Season']=g.Season.agg(lambda s:', '.join(map(str,sorted(set(s)))))
    t['Source discrepancies']=g['Conventional coverage'].agg(lambda s:int((s!='Matched totals').sum()))
    t['HS']=g.HS.max()
    best=d[d['Bowling Innings']>0].sort_values(['BBI W','BBI R'],ascending=[False,True]).drop_duplicates(keys).set_index(keys)
    t=t.join(best[['BBI W','BBI R']]);t=t.reset_index().rename(columns=RENAME)
    # Null conventional / smart values remain null; zero wickets for actual bowling innings.
    for col in ['Wickets','ESPN Wickets']:
        t[col]=t[col].fillna(0)
    t['Average']=div(t.Runs,t.Dismissals); t['Strike Rate']=100*div(t.Runs,t['Balls Faced']); t['Bowling Average']=div(t['Runs Conceded'],t.Wickets);t['Bowling SR']=div(t['Balls Bowled'],t.Wickets);t['Economy']=6*div(t['Runs Conceded'],t['Balls Bowled']);
    t['Dot Ball %']=100*div(t['Batting Dots'],t['Balls Faced']);t['Boundary %']=100*div(t['4s']+t['6s'],t['Balls Faced']);t['Balls per Boundary']=div(t['Balls Faced'],t['4s']+t['6s']);t['Balls per Dismissal']=div(t['Balls Faced'],t.Dismissals)
    t['Bowling Dot %']=100*div(t['Bowling Dots'],t['Balls Bowled']);t['Bowling Boundary %']=100*div(t['4s Conceded']+t['6s Conceded'],t['Balls Bowled']);
    t['Overs']=t['Balls Bowled'].fillna(0).astype(int).map(lambda n:f'{n//6}.{n%6}');t['BBI']=t.apply(lambda r:f"{int(r['BBI W'])}/{int(r['BBI R'])}" if pd.notna(r['BBI W']) else '—',axis=1)
    t['Smart Runs/Actual Runs']=div(t['Smart Runs'],t['ESPN Runs']);t['Smart Wickets/Actual Wickets']=div(t['Smart Wickets'],t['ESPN Wickets'])
    for k in ['Batting','Bowling','Total']:t[k+' Impact/Match']=div(t[k+' Impact'],t.Matches)
    t['Batting Impact/Innings']=div(t['Batting Impact'],t['ESPN Batting Innings']);t['Bowling Impact/Innings']=div(t['Bowling Impact'],t['ESPN Bowling Innings'])
    # Cross-source denominator valid only when totals agree; no invented rate for discrepant rows.
    valid=t['Source discrepancies']==0
    t['Batting Impact/Ball']=div(t['Batting Impact'],t['Balls Faced']).where(valid);t['Bowling Impact/Over']=(6*div(t['Bowling Impact'],t['Balls Bowled'])).where(valid)
    return t

# Additional conventional ratios use summed numerators, never means of rates.
EXTRA_BAT=['Runs/Match','Runs/Innings','Boundary Runs %','50+ Scores','50+ Conversion %']
EXTRA_BOWL=['Wickets/Match','Wickets/Innings','Runs per Legal Ball','4+ Wicket Hauls']

def enrich(t):
    if t.empty:
        for c in EXTRA_BAT+EXTRA_BOWL:t[c]=pd.Series(dtype=float)
        return t
    t=t.copy()
    t['Runs/Match']=div(t.Runs,t.Matches)
    t['Runs/Innings']=div(t.Runs,t['Batting Innings'])
    t['Boundary Runs %']=100*div(4*t['4s']+6*t['6s'],t.Runs)
    t['50+ Scores']=t['50s']+t['100s']
    t['50+ Conversion %']=100*div(t['100s'],t['50+ Scores'])
    t['Wickets/Match']=div(t.Wickets,t.Matches)
    t['Wickets/Innings']=div(t.Wickets,t['Bowling Innings'])
    t['Runs per Legal Ball']=div(t['Runs Conceded'],t['Balls Bowled'])
    t['4+ Wicket Hauls']=t['4W']+t['5W']
    return t

CONV_BAT=[c for c in BAT if not any(x in c for x in ('Smart','Impact','ESPN','discrepancies'))]+EXTRA_BAT
CONV_BOWL=[c for c in BOWL if not any(x in c for x in ('Smart','Impact','ESPN','discrepancies'))]+EXTRA_BOWL

def load_matches():
    return (pd.read_csv(ROOT/'match_stats.csv.gz'),pd.read_csv(ROOT/'appearances.csv.gz'))

def conventional_aggregate(m, appearances, season, by_season=False):
    keys=['Season','ID','Team']
    # Retain appearances even when the player did not bat or bowl.
    a=appearances.groupby(keys).Match.nunique().rename('matches').reset_index()
    count=[c for c in SUM_COLS if c in m]
    g=m.groupby(keys)
    v=g[count].sum().join(g.HS.max())
    best=m[m['Bowling Innings']>0].sort_values(['BBI W','BBI R'],ascending=[False,True]).drop_duplicates(keys).set_index(keys)
    v=v.join(best[['BBI W','BBI R']]).reset_index()
    a=a.merge(v,on=keys,how='outer')
    names=season.sort_values('Season').drop_duplicates('ID',keep='last')[['ID','Player']]
    a=a.merge(names,on='ID',how='left')
    a['Player']=a.Player.fillna(a.ID.astype(str))
    a[count+['HS']]=a[count+['HS']].fillna(0)
    for c in SUM_COLS:
        if c not in a:a[c]=np.nan
    a['Conventional coverage']='Matched totals'
    return enrich(aggregate(a,by_season))
