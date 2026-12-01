"""AI：排参观顺序（遗传算法 GA；加上局部搜索就是 Memetic）"""
import random


def decode(order, table, budget):
    """照顺序走，来不及的地点跳过。返回（去了哪些，分钟）"""
    route, now, time = [], 0, 0
    for p in order:
        if time + table[now][p] <= budget + 1e-9:
            time += table[now][p]
            route.append(p)
            now = p
    return route, time


def score(order, table, budget):
    """去的地点越多越好；一样多，越快越好"""
    route, time = decode(order, table, budget)
    return len(route) + 0.999 * (1 - time / budget)


def crossover(a, b, rng):
    """交叉：保留 a 的一段，其余照 b 的顺序补"""
    i, j = sorted(rng.sample(range(len(a) + 1), 2))
    rest = [x for x in b if x not in a[i:j]]
    return rest[:i] + a[i:j] + rest[i:]


def mutate(p, rng):
    """变异：交换两个地点"""
    p = p[:]
    i, j = rng.sample(range(len(p)), 2)
    p[i], p[j] = p[j], p[i]
    return p


def neighbours(p):
    """局部搜索的小改动：倒转一段，或搬走一个地点"""
    for i in range(len(p)):
        for j in range(i + 2, len(p) + 1):
            yield p[:i] + p[i:j][::-1] + p[j:]
    for i in range(len(p)):
        rest = p[:i] + p[i + 1:]
        for j in range(len(p)):
            if j != i:
                yield rest[:j] + [p[i]] + rest[j:]


def optimize(table, budget, memetic=True, seed=0, limit=6000, size=60):
    """返回最好的顺序。limit：最多打几次分（两种算法一样多，比较才公平）"""
    places = list(range(1, len(table)))
    if len(places) < 2:
        return places
    rng, used, improved = random.Random(seed), 0, []

    def rate(order):
        nonlocal used
        used += 1
        return score(order, table, budget), order

    def improve(best):
        """变好才留下，直到怎么改都不会更好"""
        better = True
        while better:
            better = False
            for p in neighbours(best[1]):
                if used >= limit:
                    return best
                new = rate(p)
                if new[0] > best[0] + 1e-9:
                    best, better = new, True
                    break
        return best

    def choose():
        return max(rng.sample(pop, 3))[1]             # 随机 3 个，选最好的

    pop = [rate(rng.sample(places, len(places))) for _ in range(size)]
    while True:
        pop.sort(reverse=True)
        if memetic:
            for k in range(3):                        # 改进前 3 名
                if pop[k][1] not in improved:
                    pop[k] = improve(pop[k])
                    improved.append(pop[k][1])
            pop.sort(reverse=True)
        if used >= limit:
            return pop[0][1]
        new = pop[:2]                                 # 最好的 2 个直接留下
        while len(new) < size and used < limit:
            child = crossover(choose(), choose(), rng) if rng.random() < 0.9 else choose()
            if rng.random() < 0.25:
                child = mutate(child, rng)
            new.append(rate(child))
        if len(new) >= 3:
            pop = new
