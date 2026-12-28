def fixture(n):
    lines = []
    for i,name in enumerate(['cat','dog','bird','snake','hamster','lizard'],1):
        lines.append(f"INSERT INTO types VALUES ({i},'{name}');")
    for i,name in enumerate(['surgery','dentistry','radiology','nutrition'],1):
        lines.append(f"INSERT INTO specialties VALUES ({i},'{name}');")
    for i in range(1,n//4+1):
        lines.append(f"INSERT INTO vets VALUES ({i},'Sam','Smith');")
        if i%5:
            lines.append(f"INSERT INTO vet_specialties VALUES ({i},{1+i%4});")
    pet=visit=0
    for i in range(1,n+1):
        surname=['Jones','Patel','Clark','Smith','Green','Lewis','Baker','Martin'][i%8]
        lines.append(f"INSERT INTO owners VALUES ({i},'Alex','{surname}','{i} Sample Way','Testville','{5000000000+i}');")
        for j in range(0 if i%17==0 else 1+int(i%3==0)):
            pet+=1
            lines.append(f"INSERT INTO pets VALUES ({pet},'Pet{pet}','2020-05-01',{pet%6+1},{i});")
            for v in range(pet%4):
                visit+=1
                lines.append(f"INSERT INTO visits VALUES ({visit},{pet},'2024-01-0{v+1}','Checkup');")
    return '\n'.join(lines)+'\n'

def cases(n):
    names = ['Patel','Jones'] if n==160 else ['Green','Smith','Martin']
    groups={'owners':['owners'],'search':['owners?lastName='+s for s in names],
            'lookup':['owners/1','owners/17','owners/'+str(n)],'pets':['pets'],
            'visits':['visits'],'vets':['vets'],'types':['pettypes'],'specialties':['specialties'],
            'detail':['pets/1','visits/1','vets/1','pettypes/1','specialties/1']}
    return [dict(family=g,path='/petclinic/api/'+x,status=200,compact=True,load=True,protect=x=='owners/1') for g,paths in groups.items() for x in paths]
