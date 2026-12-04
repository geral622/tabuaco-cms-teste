#!/usr/bin/env python3
"""Gera publicacoes.json a partir das coleções do Pages CMS; só stdlib."""
import json,re,pathlib,datetime
BASE=pathlib.Path(__file__).resolve().parents[1]
ALLOWED=('titulo','data','resumo','texto','descricao','documento','imagem','imagem_alt','orgao')
def parse_md(text):
    text=text.lstrip('\ufeff').replace('\r\n','\n')
    if not text.startswith('---\n'):
        return {'texto':text.strip()}
    parts=text.split('\n---',1)
    if len(parts)<2:return {'texto':text.strip()}
    head=parts[0][4:].splitlines()
    body=parts[1].lstrip('\n').strip()
    out={};current=None;buf=[];style=''
    def flush():
        nonlocal current,buf
        if current:
            if style=='>':
                # YAML folded: juntar linhas simples, mas preservar parágrafos
                import re as _re
                raw='\n'.join(buf).strip()
                out[current]=_re.sub(r'(?<=\S)\n(?=\S)', ' ', raw)
            else:out[current]='\n'.join(buf).strip()
        current=None;buf=[]
    for line in head:
        m=re.match(r'^([A-Za-z_][\w-]*):\s*(.*)$',line)
        if m:
            flush();name,val=m.group(1),m.group(2).strip()
            if re.fullmatch(r'[|>][-+]?\s*',val):current=name;style=val[0]
            elif val.startswith('"') and val.endswith('"'):
                try:out[name]=json.loads(val)
                except:out[name]=val[1:-1]
            elif val.startswith("'") and val.endswith("'"):out[name]=val[1:-1].replace("''", "'")
            else:out[name]=val
        elif current is not None and (line.startswith(' ') or not line):buf.append(line[2:] if line.startswith('  ') else line.lstrip())
    flush()
    if body and not out.get('texto') and not out.get('descricao'):out['texto']=body
    return out

def read_collection(name):
    folder=BASE/name
    entries=[]
    for path in sorted(folder.glob('*')):
        if not path.is_file() or path.suffix.lower() not in ('.md','.markdown','.json'):continue
        try:
            if path.suffix.lower()=='.json':data=json.loads(path.read_text(encoding='utf-8-sig'))
            else:data=parse_md(path.read_text(encoding='utf-8-sig'))
            if not isinstance(data,dict):continue
            entry={k:str(data[k]) for k in ALLOWED if data.get(k) is not None}
            if not entry.get('titulo'):continue
            entries.append((path.suffix.lower(),entry))
        except Exception as exc:
            print('AVISO: documento ignorado:',path,exc)
    # Elimina os exemplos JSON antigos quando já existe algum documento publicado pelo CMS.
    if any(ext in ('.md','.markdown') for ext,_ in entries):
        entries=[(ext,data) for ext,data in entries if ext in ('.md','.markdown')]
    result=[data for _,data in entries]
    result.sort(key=lambda d:d.get('data',''),reverse=True)
    return result

output={'gerado_em':datetime.datetime.now(datetime.timezone.utc).isoformat(),'noticias':read_collection('noticias'),'editais':read_collection('editais'),'atas':read_collection('atas')}
(BASE/'publicacoes.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Ficheiro gerado:',len(output['noticias']),'notícias e',len(output['editais']),'editais e',len(output['atas']),'atas')
