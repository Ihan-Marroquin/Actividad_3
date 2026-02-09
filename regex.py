from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
from matplotlib.lines import Line2D

# ---------- Código Java a analizar ----------
codigo_java = """public class PotionBrewer {
 private static final double HERB_PRICE = 5.50;
 private static final int MUSHROOM_PRICE = 3;
 private String brewerName;
 private double goldCoins;
 private int potionsBrewed;
 public PotionBrewer(String name, double startingGold) {
  this.brewerName = name;
  this.goldCoins = startingGold;
  this.potionsBrewed = 0;
 }
 public static void main(String[] args) {
  PotionBrewer wizard = new PotionBrewer("Gandalf, the Wise", 100.0);
  String[] ingredients = {"Mandrake Root", "Dragon Scale", "Phoenix Feather"};
  wizard.brewHealthPotion(3, 2);
  wizard.brewHealthPotion(5, 4);
  wizard.printStatus();
 }
 public void brewHealthPotion(int herbCount, int mushroomCount) {
  double totalCost = (herbCount * HERB_PRICE) + (mushroomCount * MUSHROOM_PRICE);
  if (totalCost <= this.goldCoins) {
   this.goldCoins -= totalCost;
   this.potionsBrewed++;
   System.out.println("Success! Potion brewed for " + totalCost + " gold.");
  } else {
   System.out.println("Not enough gold! Need: " + totalCost);
  }
 }
 public void printStatus() {
  System.out.println("\\n=== Brewer Status ===");
  System.out.println("Name: " + this.brewerName);
  System.out.println("Gold remaining: " + this.goldCoins);
  System.out.println("Potions brewed: " + this.potionsBrewed);
 }
}"""

# ---------------- Paso 0: Identificar lexemas y regex ------------
print("\n=== Paso 0: Identificación de lexemas y regex ===")
lexemas = {
    "Palabras clave (ejemplos)": r"\b(int|double|public|private|class|if|else|for|while|return|static|void|new|this)\b",
    "Constantes": r"[0-9]+(\.[0-9]+)?",
    "Identificadores": r"[A-Za-z_][A-Za-z0-9_]*",
    "Puntuación": r"[{}()\[\];,\.]",
    "Operadores": r"(\+\+|--|==|!=|<=|>=|&&|\|\||[+\-*/%=<>!&|^~])"
}
for k,v in lexemas.items():
    print(f"- {k}: {v}")

# Elegimos el patrón más simple: CONSTANTES INT = [0-9]+
print("\nSeleccionado para construcción directa: CONSTANTES")
print("Regex objetivo: INT = [0-9]+ (equivalente a D D* con D = 0|1|...|9)\n")

# ---------------- Paso 1: Aumentar la regex ----------------
print("=== Paso 1: Regex aumentada ===")
print("Representación: INT = D D*")
print("Regex aumentada (para construcción directa): ( D . D* ) #\n")

# ---------------- Construcción del árbol sintáctico aumentado -----------
# Asignar posiciones:
# 1..10 -> dígitos (primera D)
# 11..20 -> dígitos (D dentro de Kleene)
# 21 -> marcador '#'
pos2simbolo = {}
pos = 1
for d in "0123456789":
    pos2simbolo[pos] = d
    pos += 1
for d in "0123456789":
    pos2simbolo[pos] = d
    pos += 1
pos_final = pos
pos2simbolo[pos_final] = '#'

D1_pos = set(range(1,11))
D2_pos = set(range(11,21))

# Nodo
class Nodo:
    def __init__(self, tipo, hijos=None, pos=None):
        self.tipo = tipo  # 'leaf', 'or', 'concat', 'star'
        self.hijos = hijos or []
        self.pos = pos
        self.anulable = None
        self.primera_pos = set()
        self.ultima_pos = set()
        self.x = 0.0
        self.y = 0.0
        self.etiqueta = ""

# crear hojas y estructura
hojas = {p: Nodo('leaf', pos=p) for p in pos2simbolo.keys()}
nodo_D1 = Nodo('or', hijos=[hojas[p] for p in sorted(D1_pos)])
nodo_D2 = Nodo('or', hijos=[hojas[p] for p in sorted(D2_pos)])
nodo_star_D2 = Nodo('star', hijos=[nodo_D2])
nodo_R = Nodo('concat', hijos=[nodo_D1, nodo_star_D2])
nodo_root = Nodo('concat', hijos=[nodo_R, hojas[pos_final]])

# ---------------- Paso 2-4: Calcular anulable / primera_pos / ultima_pos ----
def calcular_propiedades(n):
    if n.tipo == 'leaf':
        n.anulable = False
        n.primera_pos = {n.pos}
        n.ultima_pos = {n.pos}
    elif n.tipo == 'or':
        for h in n.hijos: calcular_propiedades(h)
        n.anulable = any(h.anulable for h in n.hijos)
        n.primera_pos = set().union(*(h.primera_pos for h in n.hijos))
        n.ultima_pos = set().union(*(h.ultima_pos for h in n.hijos))
    elif n.tipo == 'concat':
        left, right = n.hijos
        calcular_propiedades(left); calcular_propiedades(right)
        n.anulable = left.anulable and right.anulable
        if left.anulable:
            n.primera_pos = left.primera_pos.union(right.primera_pos)
        else:
            n.primera_pos = set(left.primera_pos)
        if right.anulable:
            n.ultima_pos = left.ultima_pos.union(right.ultima_pos)
        else:
            n.ultima_pos = set(right.ultima_pos)
    elif n.tipo == 'star':
        child = n.hijos[0]
        calcular_propiedades(child)
        n.anulable = True
        n.primera_pos = set(child.primera_pos)
        n.ultima_pos = set(child.ultima_pos)
    else:
        raise RuntimeError("Tipo nodo desconocido")

calcular_propiedades(nodo_root)

# Etiquetado tipo C1,P1,S1,L#
cont = {'concat':0,'or':0,'star':0,'leaf':0}
def etiquetar(n):
    if n.tipo == 'leaf':
        n.etiqueta = f"L{n.pos}"
    elif n.tipo == 'concat':
        cont['concat'] += 1; n.etiqueta = f"C{cont['concat']}"
    elif n.tipo == 'or':
        cont['or'] += 1; n.etiqueta = f"P{cont['or']}"
    elif n.tipo == 'star':
        cont['star'] += 1; n.etiqueta = f"S{cont['star']}"
    for h in n.hijos: etiquetar(h)

etiquetar(nodo_root)

# Mostrar primera/ultima (Paso 3 y 4)
print("=== Paso 2-4: Árbol (concepto) y propiedades por nodo ===")
def mostrar_props(n, nivel=0):
    pref = "  "*nivel
    if n.tipo == 'leaf':
        print(f"{pref}Hoja {n.etiqueta} pos {n.pos}: símbolo='{pos2simbolo[n.pos]}', anulable={n.anulable}, primera={sorted(n.primera_pos)}, ultima={sorted(n.ultima_pos)}")
    else:
        print(f"{pref}{n.etiqueta} ({n.tipo}): anulable={n.anulable}, primera={sorted(n.primera_pos)}, ultima={sorted(n.ultima_pos)}")
        for h in n.hijos: mostrar_props(h, nivel+1)
mostrar_props(nodo_root)

# ---------------- Paso 5: Calcular siguiente_pos y mostrar tabla ---
siguiente_pos = {p:set() for p in pos2simbolo.keys()}
def calcular_siguiente(n):
    if n.tipo == 'concat':
        left, right = n.hijos
        calcular_siguiente(left); calcular_siguiente(right)
        for i in left.ultima_pos:
            siguiente_pos[i].update(right.primera_pos)
    elif n.tipo == 'star':
        child = n.hijos[0]
        calcular_siguiente(child)
        for i in child.ultima_pos:
            siguiente_pos[i].update(child.primera_pos)
    elif n.tipo == 'or':
        for h in n.hijos: calcular_siguiente(h)
    elif n.tipo == 'leaf':
        pass

calcular_siguiente(nodo_root)

print("\n=== Paso 5: Tabla de SIGUIENTE_POS (Pos | Símbolo | Siguiente_pos) ===")
print(f"{'Pos':>4} | {'Símbolo':^7} | {'Siguiente_pos':^30}")
print("-"*52)
for p in sorted(siguiente_pos.keys()):
    sym = pos2simbolo[p]
    sig = ",".join(str(x) for x in sorted(siguiente_pos[p])) if siguiente_pos[p] else ""
    print(f"{p:>4} | {sym:^7} | {sig:30}")

# ---------------- Paso 6-7: TRANSICIONES y AUTÓMATA no minimizado -------------
alfabeto = list("0123456789")
estado_inicial = frozenset(nodo_root.primera_pos)
estados = [estado_inicial]
trans = {}
cola = [estado_inicial]
aceptantes = set()
while cola:
    S = cola.pop(0)
    if pos_final in S: aceptantes.add(S)
    for a in alfabeto:
        U=set()
        for p in S:
            if pos2simbolo[p]==a:
                U.update(siguiente_pos[p])
        Uf = frozenset(U)
        trans[(S,a)]=Uf
        if Uf and Uf not in estados:
            estados.append(Uf); cola.append(Uf)

def agrupa_simbolos(simbs):
    if not simbs: return ""
    nums = sorted(int(s) for s in simbs)
    ranges=[]
    start=prev=nums[0]
    for n in nums[1:]:
        if n==prev+1:
            prev = n
        else:
            if start==prev:
                ranges.append(str(start))
            else:
                ranges.append(f"{start}-{prev}")
            start=prev=n
            prev=n
    # add last
    if start==prev:
        ranges.append(str(start))
    else:
        ranges.append(f"{start}-{prev}")
    return ",".join(ranges)

# Imprimir transiciones agrupadas por destino (Paso 6)
etq = {s:f"S{i}" for i,s in enumerate(estados)}
print("\n=== Paso 6: Transiciones (estado, símbolo -> estado_destino) ===")
for s in estados:
    # construir map destino -> símbolos
    mapa = {}
    for a in alfabeto:
        dest = trans.get((s,a), frozenset())
        if dest:
            mapa.setdefault(dest, []).append(a)
    print(f"{etq[s]} = {sorted(list(s))}:")
    if not mapa:
        print("  (sin transiciones por dígitos)")
    else:
        for dest, syms in mapa.items():
            label = agrupa_simbolos(syms)
            print(f"  {etq[s]} --[{label}]--> {etq.get(dest,str(sorted(dest)))}")

print("\n=== Paso 7: Autómata NO minimizado (estados) ===")
for s in estados:
    flags=[]
    if s==estado_inicial: flags.append("start")
    if s in aceptantes: flags.append("acept")
    print(f" {etq[s]}: posiciones={sorted(list(s))} {' '.join(flags)}")

# Dibujar árbol con tamaño dinámico (ancho según # hojas) - paso 2 (imagen)
def asignar_coordenadas(root, x_min=0.02, x_max=0.98, y_step=0.12):
    leaves = []
    def collect(n):
        if n.tipo=='leaf': leaves.append(n)
        else:
            for h in n.hijos: collect(h)
    collect(root)
    m = len(leaves)
    for i,leaf in enumerate(leaves):
        leaf.x = x_min + i*(x_max-x_min)/(m-1 if m>1 else 1)
        leaf.y = 0.05
    maxp = profundidad(root)
    def assign(n, nivel=0):
        if n.tipo!='leaf':
            for h in n.hijos: assign(h, nivel+1)
            n.x = sum(h.x for h in n.hijos)/len(n.hijos)
            n.y = 0.05 + (maxp - nivel) * y_step + 0.02
    assign(root)

def profundidad(n):
    if n.tipo=='leaf': return 0
    return 1 + max(profundidad(h) for h in n.hijos)
asignar_coordenadas(nodo_root)

def dibujar_arbol_grande(nombre="arbol.png"):
    # anchura dinámica
    hojas = [h for h in pos2simbolo.keys() if pos2simbolo[h] is not None]
    ancho = max(12, len(hojas) * 0.6)  # ancho en pulgadas
    alto = max(8, 3 + profundidad(nodo_root)*1.2)
    fig, ax = plt.subplots(figsize=(ancho, alto), dpi=150)
    ax.axis('off')
    # edges
    def draw_edges(n):
        for h in n.hijos:
            ax.add_line(Line2D([n.x, h.x],[n.y, h.y], linewidth=1, color='black'))
            draw_edges(h)
    draw_edges(nodo_root)
    # nodes
    def draw_node(n):
        w = 0.26 if n.tipo!='leaf' else 0.16
        h = 0.12 if n.tipo!='leaf' else 0.09
        color = {'concat':'#cfe7ff','or':'#dfffd9','star':'#ffe9cc','leaf':'#ffffff'}[n.tipo]
        rect = FancyBboxPatch((n.x-w/2, n.y-h/2), w, h, boxstyle="round,pad=0.02", facecolor=color, edgecolor='black')
        ax.add_patch(rect)
        if n.tipo=='leaf':
            txt = f"{n.etiqueta}\\npos {n.pos}: '{pos2simbolo[n.pos]}'\\nanulable: {n.anulable}\\nprim: {sorted(n.primera_pos)}\\nult: {sorted(n.ultima_pos)}"
        else:
            txt = f"{n.etiqueta} ({n.tipo})\\nanulable: {n.anulable}\\nprim: {sorted(n.primera_pos)}\\nult: {sorted(n.ultima_pos)}"
        ax.text(n.x, n.y, txt, ha='center', va='center', fontsize=10)
        for h in n.hijos: draw_node(h)
    draw_node(nodo_root)
    ax.set_title("Árbol sintáctico aumentado (anulable / primera_pos / ultima_pos)", fontsize=18)
    fig.savefig(nombre, bbox_inches='tight')
    plt.close(fig)
    print(f"Imagen árbol (grande) guardada: {nombre}")

dibujar_arbol_grande("arbol.png")

# ---------------- Paso 8: Minimización por partición (Pi0, Pi1, ...) ----------------
Pi = []
acep = set([s for s in estados if s in aceptantes])
noacep = set([s for s in estados if s not in aceptantes])
if acep: Pi.append(acep)
if noacep: Pi.append(noacep)

print("\n=== Paso 8: Minimización por partición (mostrar Pi0, Pi1, ...) ===")
print("Pi0 = {")
for i,b in enumerate(Pi):
    print(f"  B{i} = {[etq[s] for s in b]}")
print("}")

iteracion = 0
while True:
    iteracion += 1
    nueva = []
    cambios = False
    print(f"\nRefinamiento Pi{iteracion}:")
    for bloque in Pi:
        firmas = {}
        for s in bloque:
            firma = []
            for a in alfabeto:
                dest = trans.get((s,a), frozenset())
                idx = None
                for j,b in enumerate(Pi):
                    if dest in b:
                        idx = j; break
                firma.append(idx)
            firma = tuple(firma)
            firmas.setdefault(firma, set()).add(s)
        if len(firmas)==1:
            nueva.append(bloque)
            print(f"  Bloque sin cambio: {[etq[x] for x in bloque]}")
        else:
            k=0
            for sub in firmas.values():
                print(f"  Sub{k}: {[etq[x] for x in sub]}")
                nueva.append(sub); k+=1
            cambios = True
    Pi = nueva
    if not cambios:
        print("Partición estable alcanzada.")
        break

print("\nPartición final:")
for i,b in enumerate(Pi):
    print(f"  B{i} = {[etq[s] for s in b]}")

# construir DFA minimizado
bloques = [frozenset(b) for b in Pi]
map_estado_bloque = {}
for b in bloques:
    for s in b: map_estado_bloque[s]=b

trans_min = {}
acep_min = set()
inicio_min = map_estado_bloque[estado_inicial]
for b in bloques:
    rep = next(iter(b))
    if rep in aceptantes: acep_min.add(b)
    for a in alfabeto:
        dest = trans.get((rep,a), frozenset())
        trans_min[(b,a)] = map_estado_bloque.get(dest, frozenset())

print("\n=== Paso 9: Autómata minimizado (bloques como estados) ===")
for i,b in enumerate(bloques):
    flags=[]
    if b==inicio_min: flags.append("start")
    if b in acep_min: flags.append("acept")
    print(f" Q{i}: {[etq[s] for s in b]} {flags}")

# dibujar DFA (tamaño dinámico si hay muchos estados)
def dibujar_dfa(estados_lista, trans_table, acept_set, nombre="dfa.png"):
    n = max(3, len(estados_lista))
    ancho = max(8, 1 + n*1.2)
    fig, ax = plt.subplots(figsize=(ancho,4), dpi=150)
    ax.axis('off')
    xs = [0.05 + i*(0.9/(len(estados_lista)-1) if len(estados_lista)>1 else 0) for i in range(len(estados_lista))]
    coords = {estados_lista[i]:(xs[i],0.5) for i in range(len(estados_lista))}
    for s,(x,y) in coords.items():
        circ = Circle((x,y),0.06); ax.add_patch(circ)
        label = etq[s]
        ax.text(x,y,label,ha='center',va='center',fontsize=10)
        if s in acept_set: ax.add_patch(Circle((x,y),0.07, fill=False, linewidth=2))
    for s in estados_lista:
        labels_dest={}
        for a in alfabeto:
            dest = trans_table.get((s,a), frozenset())
            if dest: labels_dest.setdefault(dest,[]).append(a)
        x1,y1 = coords[s]
        for dest, syms in labels_dest.items():
            x2,y2 = coords.get(dest,(0.98,0.2))
            ax.annotate("", xy=(x2,y2), xytext=(x1,y1), arrowprops=dict(arrowstyle="->"))
            etiqueta = agrupa_simbolos(syms)
            ax.text((x1+x2)/2, (y1+y2)/2 + 0.05, etiqueta, fontsize=8, ha='center')
    fig.savefig(nombre, bbox_inches='tight'); plt.close(fig)
    print(f"Imagen DFA guardada: {nombre}")

dibujar_dfa(estados, trans, aceptantes, "dfa.png")
# dibujar minimizado (bloques como estados)
def dibujar_min(bloques_lista, trans_min_table, acept_min_set, nombre="dfa_min.png"):
    n = max(2, len(bloques_lista))
    ancho = max(6, 1 + n*1.2)
    fig, ax = plt.subplots(figsize=(ancho,3), dpi=150)
    ax.axis('off')
    xs = [0.1 + i*(0.8/(len(bloques_lista)-1) if len(bloques_lista)>1 else 0) for i in range(len(bloques_lista))]
    coords = {bloques_lista[i]:(xs[i],0.5) for i in range(len(bloques_lista))}
    for b,(x,y) in coords.items():
        circ = Circle((x,y),0.06); ax.add_patch(circ)
        idx = bloques_lista.index(b)
        ax.text(x,y,f"Q{idx}",ha='center',va='center',fontsize=10)
        if b in acept_min_set: ax.add_patch(Circle((x,y),0.07, fill=False, linewidth=2))
    for b in bloques_lista:
        labels_dest={}
        for a in alfabeto:
            dest = trans_min_table.get((b,a), frozenset())
            if dest: labels_dest.setdefault(dest,[]).append(a)
        x1,y1 = coords[b]
        for dest, syms in labels_dest.items():
            x2,y2 = coords.get(dest,(0.98,0.2))
            ax.annotate("", xy=(x2,y2), xytext=(x1,y1), arrowprops=dict(arrowstyle="->"))
            etiqueta = agrupa_simbolos(syms)
            ax.text((x1+x2)/2,(y1+y2)/2 + 0.05, etiqueta, fontsize=8, ha='center')
    fig.savefig(nombre, bbox_inches='tight'); plt.close(fig)
    print(f"Imagen DFA minimizado guardada: {nombre}")

dibujar_min(bloques, trans_min, acep_min, "dfa_min.png")

# ---------------- Demostración final: reconocer lexemas reales del código --------------
def simular(cadena):
    print(f"\nSimulación paso a paso para '{cadena}':")
    S = estado_inicial
    print(f" Estado inicial: S0 = {sorted(list(S))}")
    paso = 0
    for ch in cadena:
        paso += 1
        destino = trans.get((S,ch), frozenset())
        print(f"  Paso {paso}: leyendo '{ch}' -> {sorted(list(destino))}")
        S = destino
    print(" Resultado final:", "ACEPTADA" if S in aceptantes else "RECHAZADA")

print("\n=== Demostración con literales del código ===")
simular("3")
simular("5")
simular("100")
simular("350")
simular("") 

print("\nListo. Archivos generados: arbol.png, dfa.png, dfa_min.png")
