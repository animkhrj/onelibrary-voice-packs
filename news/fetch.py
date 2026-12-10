#!/usr/bin/env python3
"""Public RSS headlines only. No article text or publisher images are persisted."""
import concurrent.futures, datetime as dt, email.utils, hashlib, html, json, re, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).parent
FEEDS={
 'Book Riot':('https://bookriot.com/feed/','bookriot.com'),
 'Guardian Books':('https://www.theguardian.com/books/rss','theguardian.com'),
 'NPR Books':('https://feeds.npr.org/1032/rss.xml','npr.org'),
 'Literary Hub':('https://lithub.com/feed/','lithub.com'),
 'Global Voices':('https://globalvoices.org/-/topics/literature/feed/','globalvoices.org'),
 'The Conversation':('https://theconversation.com/au/books/articles.atom','theconversation.com'),
}
RULES=[('Awards','awards',r'\b(award|awards|prize|prizes|shortlist|longlist|winner|winners|booker)\b'),('Adaptations','adaptations',r'\b(adaptation|adaptations|adapted|netflix|hbo|film|movie|screen|television)\b'),('Sequels','sequels',r'\b(sequel|sequels|prequel|trilogy|next installment)\b'),('Coming soon','coming-soon',r'\b(upcoming|forthcoming|coming soon|coming in|cover reveal|announces|announced)\b'),('New releases','new-releases',r'\b(new book|new books|new novel|new novels|new release|new releases|out now|out this|released|debut)\b'),('Bestsellers','bestsellers',r'\b(bestseller|bestsellers|bestselling|best-selling|chart|charts)\b'),('Author news','authors',r'\b(author|authors|writer|writers|interview|dies|died|obituary)\b'),('Publishing','publishing',r'\b(publisher|publishers|publishing|deal|acquisition|bookshop|bookstore|library|libraries|banned|censorship)\b')]
def classify(title):
 for label,art,pattern in RULES:
  if re.search(pattern,title,re.I): return label,art
 for pattern,art in [(r'interview','interviews'),(r'book club','bookclubs'),(r'audiobook','audiobooks'),(r'children|young adult','children'),(r'translat|world','world-literature'),(r'library','libraries')]:
  if re.search(pattern,title,re.I): return 'Books & culture',art
 return 'Books & culture','literary-news'
def clean(value): return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',value or ''))).strip()
def dateparse(value):
 try:return email.utils.parsedate_to_datetime(value).astimezone(dt.timezone.utc)
 except (ValueError,TypeError):return dt.datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(dt.timezone.utc)
def parse(data,source,host,now):
 root=ET.fromstring(data); rows=root.findall('./channel/item') or root.findall('{http://www.w3.org/2005/Atom}entry'); out=[]
 for node in rows:
  atom=node.tag.endswith('entry');prefix='{http://www.w3.org/2005/Atom}' if atom else ''
  title=clean(node.findtext(prefix+'title'));link=node.find(prefix+'link')
  url=(link.get('href','') if atom and link is not None else node.findtext('link','')).strip()
  u=urllib.parse.urlsplit(url)
  if u.scheme!='https' or not(u.hostname==host or (u.hostname or '').endswith('.'+host)) or u.username or u.password:continue
  if not title or len(title)>600:continue
  if source=='The Conversation' and '/books/' not in FEEDS[source][0]:
   cats=' '.join(x.get('term','') for x in node.findall(prefix+'category'))
   if not re.search(r'\b(book|books|literary|literature|novel|novels|publishing|booker|author|authors)\b',title+' '+cats,re.I):continue
  try:published=dateparse(node.findtext(prefix+('published' if atom else 'pubDate')) or node.findtext(prefix+'updated') or '')
  except (ValueError,TypeError,OverflowError):continue
  if published>now+dt.timedelta(hours=24) or published<now-dt.timedelta(days=90):continue
  category,art=classify(title)
  # Canonical URL retains meaningful query parameters but removes tracking.
  query=urllib.parse.urlencode([(k,v) for k,v in urllib.parse.parse_qsl(u.query) if not k.startswith('utm_')])
  url=urllib.parse.urlunsplit((u.scheme,u.netloc,u.path,query,''))
  out.append(dict(id=url,title=title,source=source,date=published.isoformat(),url=url,category=category,art=art))
 return out

def main():
 now=dt.datetime.now(dt.timezone.utc);dest=ROOT/'headlines.json'
 try:old=json.loads(dest.read_text())
 except (OSError,ValueError):old={}
 records={x['id']:x for x in old.get('items',[])};states={}
 def fetch(pair):
  source,(url,host)=pair
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'OneLibrary/1.0 (+https://onelibraryapp.pages.dev/; daily public headline index)'})
   with urllib.request.urlopen(req,timeout=25) as r:
    data=r.read(2500001)
    if len(data)>2500000:raise ValueError('oversize feed')
   items=parse(data,source,host,now)
   if not items:raise ValueError('no eligible book headlines')
   return source,items,None
  except Exception as e:return source,[],type(e).__name__
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for source,items,error in pool.map(fetch,FEEDS.items()):
   states[source]={'ok':error is None,'count':len(items),'checked':now.isoformat()}
   if error:states[source]['error']=error
   for item in items:records[item['id']]=item
   print(source,len(items),error or 'OK')
 # Retain source history through transient failures; remove expired items, dedupe titles.
 items=sorted(records.values(),key=lambda x:x['date'],reverse=True);seen=set();result=[]
 for x in items:
  key=re.sub(r'\W+','',x['title'].lower())
  if key in seen or dateparse(x['date'])<now-dt.timedelta(days=60):continue
  seen.add(key);result.append(x)
 result=result[:300]
 if not result:raise SystemExit('No usable headlines; preserving prior output')
 dest.write_text(json.dumps({'version':1,'generated':now.isoformat(),'sources':states,'items':result},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
