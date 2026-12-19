import random,sys
r=random.Random(int(sys.argv[1]));n=r.randint(1,30)
print(n);print(*(r.randint(-20,20) for _ in range(n)))
