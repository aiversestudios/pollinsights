"""Before/after tag precision on a fixed hand-labelled sample of 100 tagged headlines (W48+W49, seed 42)."""
import sys,json; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
import news_weekly as n
smp=json.load(open(""+__import__("os").path.join(__import__("os").path.dirname(__file__),"tag_sample.json")+""))
G={0:"law_order",1:"jobs welfare",2:"roads",3:"law_order",4:"roads",5:"health",6:"drainage",7:"health",8:"welfare",9:"roads education",
10:"water",11:"",12:"health",13:"musi water",14:"roads",15:"power",16:"health",17:"roads",18:"power farmers",19:"education jobs",20:"health",
21:"roads",22:"roads",23:"law_order",24:"roads",25:"jobs",26:"jobs",27:"jobs",28:"roads",29:"law_order",30:"welfare",31:"housing welfare",
32:"education",33:"",34:"water",35:"law_order health",36:"water",37:"farmers",38:"drainage",39:"health",40:"farmers jobs",41:"garbage health",
42:"law_order",43:"water farmers",44:"",45:"roads",46:"law_order",47:"education",48:"water roads",49:"roads",50:"welfare health",51:"roads",
52:"roads",53:"welfare",54:"law_order",55:"power farmers",56:"water",57:"musi",58:"law_order",59:"drainage",60:"housing welfare",61:"drainage",
62:"farmers welfare",63:"water education",64:"health welfare",65:"roads",66:"power farmers",67:"water",68:"power",69:"law_order",70:"health",
71:"housing welfare",72:"",73:"law_order",74:"roads",75:"roads",76:"jobs",77:"education",78:"roads",79:"law_order",80:"drainage",81:"roads musi",
82:"farmers",83:"roads",84:"garbage",85:"health",86:"housing",87:"water",88:"housing jobs drainage",89:"roads",90:"water",91:"water",92:"",
93:"housing welfare",94:"farmers",95:"welfare",96:"health",97:"roads",98:"roads welfare",99:"roads"}
def score(get):
    tp=fp=fn=0
    for i,it in enumerate(smp):
        g=set(G[i].split()); p=set(c for c in get(it) if c!="other")
        tp+=len(p&g); fp+=len(p-g); fn+=len(g-p)
    return tp,fp,fn,round(tp/(tp+fp),3),round(tp/(tp+fn),3)
b=score(lambda it: it["old"])
a=score(lambda it: [] if n.is_noise(it["title"]) else n.categorize(it["title"]))
print("before tp,fp,fn,precision,recall",b); print("after ",a)
