from collections import deque
pairs = {'(':')','[':']','{':'}'}
s = open('app.py', encoding='utf-8').read()
stack = deque()
for i,ch in enumerate(s,1):
    if ch in pairs:
        stack.append((ch,i))
    elif ch in pairs.values():
        if not stack or pairs[stack[-1][0]] != ch:
            print("Unmatched closing", ch, "at", i); break
        stack.pop()
else:
    if stack:
        print("Unmatched opening", stack[-1][0], "at", stack[-1][1])
    else:
        print("Brackets balanced")
