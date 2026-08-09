from collections import defaultdict
from kernel.exceptions import ValidationError
from .portfolio_contracts import CampaignDependency,PortfolioExecutionWave

def topological_waves(*,node_ids,dependencies):
    ids=tuple(node_ids); node_set=set(ids)
    if len(ids)!=len(node_set): raise ValidationError("node IDs must be unique.")
    indegree={x:0 for x in ids}; children=defaultdict(set)
    for dep in dependencies:
        if dep.upstream_node_id not in node_set: raise ValidationError("dependency references unknown upstream node.")
        if dep.downstream_node_id not in node_set: raise ValidationError("dependency references unknown downstream node.")
        if dep.downstream_node_id not in children[dep.upstream_node_id]:
            children[dep.upstream_node_id].add(dep.downstream_node_id); indegree[dep.downstream_node_id]+=1
    ready=sorted(x for x,d in indegree.items() if d==0); waves=[]; visited=0
    while ready:
        current=tuple(ready); waves.append(PortfolioExecutionWave(len(waves),current)); nxt=[]
        for node in current:
            visited+=1
            for child in sorted(children[node]):
                indegree[child]-=1
                if indegree[child]==0: nxt.append(child)
        ready=sorted(nxt)
    if visited!=len(ids): raise ValidationError("campaign portfolio dependency graph contains a cycle.")
    return tuple(waves)
