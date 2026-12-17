import re,sys
for l in open('tune-runs.log'):
    m=re.match(r"RESULT (\S+) (.*?) \| nomold alarm episodes (\{.*?\}) \| premold FA in mold runs (\d+).*?detected (\d+/\d+).*?substrate (\{.*?\})",l)
    if m:
        nm=eval(m.group(3)); print(m.group(1),m.group(2),'FA(17d,dirty,removed,shadow)',[nm[k] for k in sorted(nm)],'pre',m.group(4),m.group(5),m.group(6))
