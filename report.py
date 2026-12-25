import duckdb
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
S=getSampleStyleSheet(); S['BodyText'].fontSize=9.5; S['BodyText'].leading=12.5
P=lambda t,s='BodyText':Paragraph(t,S[s])
H=lambda t:P(t,'Heading2')
def T(rows,w): 
    return Table([[P(str(c)) for c in r] for r in rows],colWidths=w,repeatRows=1,style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')])
B=lambda items:[P('• '+i) for i in items]
f=[P('CFO memo: night delivery','Title'),
P('<b>Decision.</b> End free night delivery now. Keep paid night delivery in Bengaluru and Mumbai on an 8-week trial. Pause it in Gurugram and Hyderabad.'),H('Evidence')]
f+=B(['<b>Nights lose money today.</b> Night margin is -Rs 21.52 per order against +Rs 97.17 by day, about Rs 6.3 lakh lost in 8 weeks. Before store cost, night orders earn Rs 48.71, so volume per store is the problem.',
'<b>Free delivery buys little that lasts.</b> Night orders per user rose 14.85% over 8 weeks, but the weekly lift fell from 37% to 0% by week 8. Margin per assigned user fell Rs 7.47 (95% CI -13.77 to -1.16).',
'<b>Only two cities are near break-even.</b> If everyone paid (projected from the control group), margin per night order is Bengaluru +7.6, Mumbai -1.1, Hyderabad -43.3, Gurugram -46.4. Break-even needs 36-38 orders per store-night; the last two cities would have about 21.'])
f+=[H('Is it a habit?'),P('Not on this evidence. 85.72% of night customers ordered at night more than once, but their daytime orders stayed flat (about 0.43 a week before and after launch in both groups). Free delivery raised total orders 3.17% with no measurable change in daytime orders.'),H('Risks and limits')]
f+=B(['Margin excludes refunds, as defined. Charging refunded GMV in full (about Rs 12.9 per night order) would turn even Bengaluru negative.',
'The paid-only figures are a projection, not a tested result. Store cost and demand may behave differently.',
'Closing Gurugram and Hyderabad nights gives up their orders and possibly some customers; the test did not measure this.',
'Only 8 weeks of nights, with no full seasonal cycle.'])
f+=[P('<b>Next step.</b> In Bengaluru and Mumbai, test 3 night stores instead of 4. If all orders moved to the remaining stores (optimistic), margin would be about +21 and +15 per order. Stop if a city is still negative after 8 weeks.'),PageBreak()]

f+=[H('1. Data quality')]
f.append(T([['Issue','Rows','Fix'],['UTC timestamps (legacy_pos) mixed with IST','102,224 raw','Add 5h30 before any date or hour filter'],['City spellings and spaces','102,359 raw','Map to 4 names; matches store city on every order'],['QA test orders (is_test, C_TEST_QA)','917','Removed'],['Duplicate orders across source systems','3,685','One row per order_id and status'],['Refunds as negative rows (-R ids)','10,128 raw','Aggregated and joined to the original order'],['Cancelled orders','8,661 after cleaning','Excluded from delivered metrics']],[210,95,210]))
f.append(P('Row counts: 340,249 raw, 339,332 after test removal, 335,647 after de-duplication = 316,981 delivered + 10,005 refunds + 8,661 cancelled. Matching identical raw rows alone finds only 1,133 duplicates.'))

f+=[H('2. Unit economics (since launch)'),P('Margin = 22% x (GMV - discount) + delivery fee - rider cost - Rs 7 packaging - night store cost. Store cost is Rs 2,300 x 16 night stores x 56 nights = Rs 20,60,800, about Rs 70 per night order.')]
con=duckdb.connect(); con.execute(open('sql/01_clean.sql').read())
x=con.sql("""select city, round(avg(v) filter(h<4),1) a, round(avg(v) filter(h between 4 and 11),1) b, round(avg(v) filter(h between 12 and 17),1) c, round(avg(v) filter(h>=18),1) d
from (select city,hour(ist) h,net_revenue-rider_cost-packaging v from orders where since_launch) group by 1 order by 1""").fetchall()
f.append(T([['City (before store cost)','00-04','04-12','12-18','18-24']]+x,[150,80,80,80,80]))
f.append(P('With store cost, night margin is: Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14. Night is not margin-positive in any city.'))

f+=[H('3. The 12 questions')]
ans=['316,981','Bengaluru 3,21,23,771.74; Mumbai 2,91,64,027.49; Gurugram 1,70,17,372.66; Hyderabad 1,68,15,852.52','16.89%','Night 475.08; day 575.30','Night 80.31%; day 66.58%. Night is promised 15 min, day 10','Night -21.52; day 97.17','Hyderabad (-52.14)','85.72% of 8,968 customers','Night 2.719%; day 1.810%','3,685 (excluding test orders)','102,224','Free 0.7467; control 0.6501; lift +14.85%']
qs=[q.strip() for q in open('sql/02_questions.sql').read().split(';') if q.strip()]
for i,(q,a) in enumerate(zip(qs,ans),1):
    f+=[P(f'<b>Q{i}. {a}</b>'),Preformatted('\n'.join(q.split('\n')[1:]),S['Code'],maxLineLength=85,newLineChars='')]
f.append(P('Queries run on the tables built by sql/01_clean.sql.'))

f+=[H('4. Experiment readout'),P('42,000 users: 21,098 free delivery, 20,902 control. Sample-ratio p = 0.34, city balance p = 0.49, pre-launch orders p = 0.83, pre-launch GMV p = 0.53.')]
f.append(T([['Metric','Free','Control','Difference (95% CI)','p'],['Night conversion','21.53%','21.18%','+0.35 pts (-0.43 to 1.14)','0.38'],['Night orders per user','0.7467','0.6501','+0.097 (0.067 to 0.126)','<0.001'],['Night AOV','475.54','474.54','+0.99 (-4.21 to 6.19)','0.71'],['Night margin per order, before store cost','37.26','61.99','-24.73 (-25.87 to -23.59)','<0.001'],['Night margin per user','27.82','40.30','-12.48 (-14.16 to -10.80)','<0.001'],['Day orders per user','3.454','3.421','+0.033 (-0.026 to 0.091)','0.28'],['All margin per user','364.37','371.84','-7.47 (-13.77 to -1.16)','0.02']],[170,60,60,155,55]))
f+=[P('Weekly lift in night orders per user, weeks 1-8: 36.6, 27.2, 12.1, 14.4, 10.2, 12.5, 7.5, 0.0%. This is a fading (novelty) effect, so the 8-week average overstates the lasting effect. Caveats: both groups share stores; week-by-week tests are noisy and uncorrected for multiple comparisons.'),
H('5. AI judgment'),P('AI (Claude) profiled the data, wrote the SQL, Python, dashboard and draft memo, and ran the tests.'),P('<b>How I checked it:</b> [FILL IN what you verified yourself]'),P('<b>Where it was wrong:</b> [FILL IN a real example you found]')]
SimpleDocTemplate('report.pdf',leftMargin=40,rightMargin=40,topMargin=36,bottomMargin=36).build(f)
