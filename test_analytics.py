from analytics import *

def test():
    d=load();m,a=load_matches()
    assert len(d)==3354 and d.ID.nunique()==809 and d.Season.nunique()==19
    assert not d.duplicated(['ID','Team','Season']).any()
    assert (d['Conventional coverage']!='Matched totals').sum()==3
    assert 1473495 not in set(m.Match) and 1473495 not in set(a.Match)
    k=enrich(aggregate(d[d.Player=='Virat Kohli'])).iloc[0]
    assert k.Runs==9336 and abs(k['Total Impact']-8311.50)<.001
    assert abs(k.Average-k.Runs/k.Dismissals)<1e-8
    p=conventional_aggregate(m[m.Season==2025],a[a.Season==2025],d)
    assert p.loc[p.Player=='Priyansh Arya','Runs'].iloc[0]==475
    assert p.loc[p.Player=='Prabhsimran Singh','Runs'].iloc[0]==549
    assert conventional_aggregate(m.iloc[:0],a.iloc[:0],d).empty
    for kind in (False,True):
        t=conventional_aggregate(m,a,d,kind)
        assert t['Total Impact'].isna().all()
    print('All checks passed.')
if __name__=='__main__':test()
