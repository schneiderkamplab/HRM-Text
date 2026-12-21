"""Strict literal-only SynLogic cipher comparison; no eval or text guessing."""
import ast,re

def payload(value):
 if not isinstance(value,list) or len(value)!=1 or not isinstance(value[0],list) or not value[0]:raise ValueError('Expected one nonempty nested payload')
 inner=value[0]
 if all(isinstance(x,str) for x in inner):
  if len(inner)==1:return inner[0]
  if all(len(x)==1 for x in inner):return ''.join(inner)
 return inner

def reference(answer):
 if not isinstance(answer,str) or not answer.startswith('[[') or not answer.endswith(']]'):raise ValueError('Invalid cipher reference')
 try:
  parsed=ast.literal_eval(answer)
  if isinstance(parsed,list) and len(parsed)==1 and isinstance(parsed[0],list) and len(parsed[0])==1 and not isinstance(parsed[0][0],str):return answer[2:-2]
  return payload(parsed)
 except (SyntaxError,ValueError):return answer[2:-2]

def verify(text,answer):
 text=text.strip()
 if text.startswith('```'):
  match=re.fullmatch(r'```(?:python)?\s*\n(.*?)\n```',text,re.S)
  if not match:return False
  text=match[1]
 try:return payload(ast.literal_eval(text))==reference(answer)
 except (SyntaxError,ValueError,TypeError,MemoryError):return False
