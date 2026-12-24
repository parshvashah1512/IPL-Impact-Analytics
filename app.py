import streamlit as st
import pandas as pd
from analytics import load,aggregate,BAT,BOWL,OVERALL
st.set_page_config(page_title='IPL Impact Analytics',layout='wide')
st.title('IPL Impact Analytics')
st.caption('2008–2026 • ESPNcricinfo Smart Stats + Cricsheet scorecard statistics')
@st.cache_data
def data():return load()
d=data()
with st.sidebar:
    st.header('Filters')
    view=st.radio('View',['Overall','By Season'])
    years=st.multiselect('Season(s)',sorted(d.Season.unique(),reverse=True),placeholder='All seasons')
    teams=st.multiselect('Team(s)',sorted(d.Team.unique()),placeholder='All teams')
    players=st.multiselect('Player(s)',sorted(d.Player.unique()),placeholder='All players')
    minimum=st.number_input('Minimum matches',min_value=0,value=0,step=1)
    exclude=st.checkbox('Exclude source discrepancies',value=False)
    st.caption('Empty selections include all values.')
f=d.copy()
if years:f=f[f.Season.isin(years)]
if teams:f=f[f.Team.isin(teams)]
if players:f=f[f.Player.isin(players)]
if exclude:f=f[f['Conventional coverage']=='Matched totals']
a=aggregate(f,view=='By Season');a=a[a.Matches>=minimum]
c=st.columns(3);c[0].metric('Players',f.ID.nunique());c[1].metric('Seasons',f.Season.nunique());c[2].metric('Source discrepancies',(f['Conventional coverage']!='Matched totals').sum())
if (f['Conventional coverage']!='Matched totals').any():st.caption('Some source totals differ. Conventional metrics use Cricsheet; official impact and Smart Stats use the API. Source discrepancies are counted in each row.')

def leaderboard(kind,cols,default):
    q=a.copy()
    if kind=='Batting':
        x,y=st.columns(2); mi=x.number_input('Minimum batting innings',0,step=1,key='bi');mr=y.number_input('Minimum runs',0,step=1,key='br');q=q[(q['Batting Innings']>0)&(q['Batting Innings']>=mi)&(q.Runs>=mr)]
    if kind=='Bowling':
        x,y=st.columns(2);mi=x.number_input('Minimum bowling innings',0,step=1,key='wi');mw=y.number_input('Minimum wickets',0,step=1,key='ww');q=q[(q['Bowling Innings']>0)&(q['Bowling Innings']>=mi)&(q.Wickets>=mw)]
    options=[c for c in cols if c in q and pd.api.types.is_numeric_dtype(q[c]) and c!='Source discrepancies'];sort=st.selectbox('Rank by',options,index=options.index(default) if default in options else 0,key=kind+'rank') if options else default
    ascending=st.checkbox('Ascending',value=False,key=kind+'asc');q=q.sort_values(sort,ascending=ascending,na_position='last') if sort in q else q
    q=q[[c for c in cols if c in q]].reset_index(drop=True);q.insert(0,'Rank',q.index+1)
    configs={c:st.column_config.NumberColumn(format='%.2f') for c in q if pd.api.types.is_float_dtype(q[c]) and c not in ['Matches','Runs','Wickets','Balls Faced','Balls Bowled','Batting Innings','Bowling Innings','Not Outs','Dismissals','100s','50s','4s','6s','Ducks','HS','3W','4W','5W','Maidens','Batting Dots','Bowling Dots','Runs Conceded','4s Conceded','6s Conceded','Wides','No Balls','ESPN Runs','ESPN Wickets','ESPN Batting Innings','ESPN Bowling Innings']}
    st.dataframe(q,hide_index=True,use_container_width=True,column_config=configs,height=650)
    st.download_button('Download CSV',q.to_csv(index=False).encode(),f'{kind.lower()}_ipl_stats.csv',key=kind+'download')

tabs=st.tabs(['Overall Impact','Batting','Bowling','Player Comparison','Data & Methodology'])
with tabs[0]:leaderboard('Overall',OVERALL,'Total Impact')
with tabs[1]:leaderboard('Batting',BAT,'Batting Impact')
with tabs[2]:leaderboard('Bowling',BOWL,'Bowling Impact')
with tabs[3]:
    names=st.multiselect('Compare players',sorted(f.Player.unique()),default=players[:4] if players else [])
    if names:
        history=aggregate(f[f.Player.isin(names)],True)
        metrics=['Runs','Average','Strike Rate','Wickets','Bowling Average','Economy','Smart Runs','Smart Wickets','Batting Impact','Bowling Impact','Total Impact','Total Impact/Match','Batting Impact/Innings','Bowling Impact/Innings']
        metric=st.selectbox('Metric',metrics,index=10)
        st.line_chart(history.pivot_table(index='Season',columns='Player',values=metric),x_label='Season',y_label=metric)
        st.dataframe(aggregate(f[f.Player.isin(names)])[['Player','Matches','Runs','Average','Strike Rate','Wickets','Batting Impact','Bowling Impact','Total Impact','Total Impact/Match']].round(2),hide_index=True,use_container_width=True)
    else:st.info('Select one or more players to compare.')
with tabs[4]:
    st.markdown('''**Sources:** ESPNcricinfo Smart Stats (user-supplied API export) and [Cricsheet](https://cricsheet.org/) IPL ball-by-ball data, linked by the [Cricsheet Register](https://cricsheet.org/register/).\n\n**Methods:** Conventional runs, innings, dismissals, milestones, boundaries, wickets and legal balls are reconstructed from regular innings (super overs excluded). Balls faced include no-balls but exclude wides. Bowling runs exclude byes, leg-byes and penalty runs. Batting dot % counts zero batter runs on non-wide deliveries; bowling dot % counts legal deliveries with zero total runs. 3W and 4W are exact; 5W includes five or more. Wides/no-balls are runs charged, not delivery counts. Overs use cricket notation. Career rates use summed numerators and denominators. Impact/Match and Impact/Innings use API match and innings counts. Cross-source impact/ball or over is withheld for discrepant selections. Total impact is the supplied figure (rounding may differ from the sum of components). Smart Runs/Wickets are not recalculated.\n\n**Limitations:** Impact data is season/team/player level. It cannot be filtered by opposition, venue, phase, innings or playoffs without match-level impact data. The archive covers 1,243 match files, not a guarantee of every official delivery. No API calls are made by this app. Public redistribution of Smart Stats requires permission; run privately until confirmed.''')
    bad=d[d['Conventional coverage']!='Matched totals'][['Season','Player','Team','runs','Runs','wickets','Wickets','battedInnings','Batting Innings','bowledInnings','Bowling Innings']]
    st.subheader('Source discrepancies');st.dataframe(bad,hide_index=True,use_container_width=True)
