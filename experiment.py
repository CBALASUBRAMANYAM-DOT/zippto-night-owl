import duckdb, numpy as np, pandas as pd
from scipy import stats
con=duckdb.connect(); con.execute(open('sql/01_clean.sql').read())
o=con.sql('select * from orders').df(); e=con.sql('select * from exp').df()
cust=pd.read_csv('data/customers.csv')
o['cm']=o.net_revenue-o.rider_cost-o.packaging
u=e[['customer_id','experiment_group']].merge(cust,on='customer_id')
def add(df,name,col=None):
    g=df.groupby('customer_id'); s=g.size() if col is None else g[col].sum()
    u[name]=u.customer_id.map(s).fillna(0)
pre=o[~o.since_launch]; post=o[o.since_launch]; night=post[post.period=='night']; day=post[post.period=='day']
add(pre,'pre_orders'); add(pre,'pre_gmv','gmv'); add(night,'night_orders'); add(day,'day_orders'); add(post,'all_orders')
add(night,'night_cm','cm'); add(day,'day_cm','cm'); add(post,'all_cm','cm')
u['converted']=(u.night_orders>0).astype(float)
t=u[u.experiment_group=='free_delivery']; c=u[u.experiment_group=='control']
print('SRM p', stats.chisquare([len(t),len(c)]).pvalue)
print('city balance p', stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group))[1])
def row(m,a,b):
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f'{m:14s} treat={a.mean():.4f} ctrl={b.mean():.4f} diff={d:.4f} CI=[{d-1.96*se:.4f},{d+1.96*se:.4f}] lift={100*d/b.mean():.2f}% p={2*stats.norm.sf(abs(d/se)):.3g}')
for m in ['pre_orders','pre_gmv','converted','night_orders','day_orders','all_orders','night_cm','day_cm','all_cm']: row(m,t[m],c[m])
def ratio(m,col,df):
    # order-level ratio, standard error clustered by customer
    out={}
    for g,x in df.groupby('experiment_group'):
        a=x.groupby('customer_id')[col].agg(['sum','size']); r=a['sum'].sum()/a['size'].sum()
        out[g]=(r, ((a['sum']-r*a['size'])**2).sum()/a['size'].sum()**2)
    (rt,vt),(rc,vc)=out['free_delivery'],out['control']; d=rt-rc; se=np.sqrt(vt+vc)
    print(f'{m:14s} treat={rt:.2f} ctrl={rc:.2f} diff={d:.2f} CI=[{d-1.96*se:.2f},{d+1.96*se:.2f}] p={2*stats.norm.sf(abs(d/se)):.3g}')
ratio('night AOV','gmv',night); ratio('night CM/order','cm',night)
print('weekly night orders per user')
night=night.assign(week=(night.ist-pd.Timestamp('2026-09-28')).dt.days//7+1)
for w,x in night.groupby('week'):
    k=x.groupby('customer_id').size()
    row(f'week {w}',t.customer_id.map(k).fillna(0),c.customer_id.map(k).fillna(0))
