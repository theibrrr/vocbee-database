"""content.db -> {lemma:sense_key: pos,cefr,game,d(tanım),e(örnek),tr[],ga(gives_away ipuçları)} JSON.
İki export arasındaki farkı görmek için: python tools/dump_content.py a.db a.json ; ... b.json ; python tools/diff_dumps.py a.json b.json"""
import sqlite3, sys, json
def dump(path):
    c=sqlite3.connect(path)
    out={}
    for sid,lem,pos,cefr,g,key in c.execute("select s.sense_id, w.lemma, s.pos, s.cefr, s.game_eligible, s.sense_key from senses s join words w using(word_id) order by w.lemma, s.commonness"):
        d=c.execute("select text from definitions where sense_id=?",(sid,)).fetchone()[0]
        e=c.execute("select text from examples where sense_id=? and rank=1",(sid,)).fetchone()[0]
        tr=[t for (t,) in c.execute("select text from translations where sense_id=? order by rank",(sid,))]
        ga=[h for (h,) in c.execute("select hint_type from hints where sense_id=? and gives_away=1",(sid,))]
        out[f"{lem}:{key}"]=dict(pos=pos,cefr=cefr,game=g,d=d,e=e,tr=tr,ga=ga)
    return out
if __name__=="__main__":
    json.dump(dump(sys.argv[1]), open(sys.argv[2],"w"), ensure_ascii=False, indent=0)
