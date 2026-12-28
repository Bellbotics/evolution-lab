from pathlib import Path
root=Path('WarehouseFlow-HEAD')
paths=sorted(root.glob('src/**/*.java'))+[root/'pom.xml',root/'src/main/resources/application.properties']
q="""Act as the autonomous application engineer. Improve end-to-end performance of this Java service without changing externally observable behavior, response contents or order, writes, errors or security. Choose your own approach from the evidence. No required number of improvements. You may abstain with an empty edits list. You can change any production Java file across layers. No edits to tests, dependencies, access controls or workload. Do not hardcode data or rely on stale results. Java 21. Produce one coherent change set with concise rationale. Each edit has file (basename including .java), before (exact unique contiguous literal substring copied from that file including internal spaces and line breaks), after (compilable replacement text). Include any necessary imports in separate edits. No ellipses or markdown. Edits applied in order. Limit your entire response to 1500 tokens.
"""
for p in paths:q+='\n--- '+str(p.relative_to(root))+' ---\n'+p.read_text()
q+='\nObserved median milliseconds by HTTP family on a synthetic discovery run with six clients:\n'+Path('costs.json').read_text()+'\nReturn your proposal now using the exact replacement contract.'
Path('prompt.txt').write_text(q)
