# genealogico_logico.py
# Árbol genealógico con un mini motor lógico (backward-chaining) en Python.
# Soporta variables como '?X' y el predicado incorporado neq/2.
# Versión corregida: standardize-apart de variables de reglas para evitar colisiones.

from dataclasses import dataclass
from typing import List, Tuple, Dict, Iterable, Optional, Set
import itertools

Term = Tuple  # Un término es una tupla: p.ej. ("padre", "luis", "carlos")
Subst = Dict[str, object]

# -------------------------
# Utilidades de unificación
# -------------------------

def is_var(x) -> bool:
    return isinstance(x, str) and x.startswith("?")

def substitute(term, theta: Subst):
    """Sustituye variables en term aplicando theta."""
    if is_var(term):
        return substitute(theta[term], theta) if term in theta else term
    if isinstance(term, tuple):
        return tuple(substitute(t, theta) for t in term)
    if isinstance(term, list):
        return [substitute(t, theta) for t in term]
    return term

def occurs_check(v: str, x, theta: Subst) -> bool:
    """Evita unificar v con una estructura que contiene v (bucle)."""
    x = substitute(x, theta)
    if v == x:
        return True
    if isinstance(x, tuple):
        return any(occurs_check(v, xi, theta) for xi in x)
    if isinstance(x, list):
        return any(occurs_check(v, xi, theta) for xi in x)
    return False

def unify(x, y, theta: Optional[Subst] = None) -> Optional[Subst]:
    """Unificación clásica con variables como strings que empiezan con '?'. """
    if theta is None:
        theta = {}
    x = substitute(x, theta)
    y = substitute(y, theta)

    if x == y:
        return theta

    if is_var(x):
        return unify_var(x, y, theta)
    if is_var(y):
        return unify_var(y, x, theta)

    if isinstance(x, tuple) and isinstance(y, tuple) and len(x) == len(y) and x[0] == y[0]:
        for xi, yi in zip(x[1:], y[1:]):
            theta = unify(xi, yi, theta)
            if theta is None:
                return None
        return theta

    return None

def unify_var(v: str, x, theta: Subst) -> Optional[Subst]:
    if v in theta:
        return unify(theta[v], x, theta)
    if is_var(x) and x in theta:
        return unify(v, theta[x], theta)
    if occurs_check(v, x, theta):
        return None
    theta = dict(theta)
    theta[v] = x
    return theta

# -------------------------
# Reglas y motor de prueba
# -------------------------

@dataclass(frozen=True)
class Rule:
    head: Term
    body: Tuple[Term, ...]  # lista de sub-metas (conjunción)
    name: str = ""

class KB:
    def __init__(self):
        self.facts: Set[Term] = set()
        self.rules: List[Rule] = []

    def add_fact(self, *fact: Term):
        for f in fact:
            self.facts.add(f)

    def add_rule(self, *rule: Rule):
        self.rules.extend(rule)

    # Predicados incorporados (builtins), por nombre
    def _builtin(self, goal: Term, theta: Subst) -> Optional[Subst]:
        pred = goal[0]
        if pred == "neq" and len(goal) == 3:
            a = substitute(goal[1], theta)
            b = substitute(goal[2], theta)
            if is_var(a) or is_var(b):
                # Si aún hay variables, posponer: forzamos desigualdad solo cuando ambos están ligados
                return None  # Devolvemos None para indicar "aún no resolvible"
            return theta if a != b else None
        return None  # no es builtin

    def _is_builtin(self, goal: Term) -> bool:
        return goal[0] in {"neq"}

    # Contador y función para standardize-apart
    _std_counter = itertools.count()

    @staticmethod
    def _standardize_rule(rule: Rule) -> Rule:
        """Devuelve una copia de la regla con variables renombradas (standardize apart)."""
        idx = next(KB._std_counter)
        mapping: Dict[str, str] = {}

        def rename_term(t):
            if isinstance(t, str) and t.startswith("?"):
                if t not in mapping:
                    mapping[t] = f"{t}_{idx}"
                return mapping[t]
            if isinstance(t, tuple):
                return tuple(rename_term(x) for x in t)
            return t

        new_head = rename_term(rule.head)
        new_body = tuple(rename_term(b) for b in rule.body)
        return Rule(new_head, new_body, rule.name)

    def prove(self, goals: List[Term], theta: Optional[Subst] = None) -> Iterable[Subst]:
        """Resuelve una lista de metas por DFS. Devuelve sustituciones."""
        if theta is None:
            theta = {}
        if not goals:
            yield theta
            return

        first, *rest = goals
        first = substitute(first, theta)

        # 1) Intentar resolver con un hecho
        for fact in list(self.facts):
            if fact[0] == first[0] and len(fact) == len(first):
                theta2 = unify(first, fact, theta)
                if theta2 is not None:
                    yield from self.prove(rest, theta2)

        # 2) Intentar resolver con reglas (estandarizando variables por cada uso)
        for rule in self.rules:
            # comprobar predicado y aridad antes de standardizar
            if rule.head[0] == first[0] and len(rule.head) == len(first):
                std_rule = KB._standardize_rule(rule)          # <-- estandarizamos aquí
                theta2 = unify(first, std_rule.head, theta)
                if theta2 is not None:
                    new_goals = list(std_rule.body) + rest
                    yield from self.prove(new_goals, theta2)

        # 3) Predicados incorporados (solo si completamente instanciables)
        if self._is_builtin(first):
            theta2 = self._builtin(first, theta)
            if theta2 is not None:
                yield from self.prove(rest, theta2)

    def ask(self, *goals: Term) -> List[Subst]:
        """Devuelve todas las soluciones (sustituciones) para las metas dadas."""
        sols = list(self.prove(list(goals)))
        # Deduplicar soluciones por asignaciones concretas
        uniq = []
        seen = set()
        for s in sols:
            # Congelar solo asignaciones a variables presentes en las metas
            relevant_vars = sorted({v for g in goals for v in vars_in(g)})
            sig = tuple((v, substitute(s.get(v, v), s)) for v in relevant_vars)
            if sig not in seen:
                seen.add(sig)
                uniq.append({v: substitute(s.get(v, v), s) for v in relevant_vars})
        return uniq

def vars_in(term) -> Set[str]:
    if is_var(term):
        return {term}
    if isinstance(term, tuple):
        out = set()
        for t in term:
            out |= vars_in(t)
        return out
    return set()

# -------------------------
# Conocimiento genealógico
# -------------------------

kb = KB()

# Sexo 
kb.add_fact(
    ("hombre", "Alberto"),
    ("hombre", "Sacarias"),
    ("hombre", "ArturoC"),
    ("hombre", "Zenón"),
    ("hombre", "Bernardo"),
    ("hombre", "ArturoO"),
    ("hombre", "Diego"),
    ("hombre", "Antonio"),
    ("hombre", "Isaac"),
)

kb.add_fact(
    ("mujer", "Emma"),     # Abuela
    ("mujer", "Luisa"),
    ("mujer", "Trinidad"),
    ("mujer", "Vero"),
    ("mujer", "Catalina"),
    ("mujer", "Emma_h"),   # Hija (diferente de la abuela)
    ("mujer", "Karen"),
)

# Padres y madres (Generación 1 → Generación 2)
kb.add_fact(
    ("padre", "Alberto", "Trinidad"),
    ("madre", "Emma", "Trinidad"),
    ("padre", "Alberto", "Vero"),
    ("madre", "Emma", "Vero"),
    ("padre", "Alberto", "Catalina"),
    ("madre", "Emma", "Catalina"),
    ("padre", "Alberto", "Emma_h"),
    ("madre", "Emma", "Emma_h"),
)

# Padres y madres (Generación 1 → Generación 2) - Línea Sacarias
kb.add_fact(
    ("padre", "Sacarias", "ArturoC"),
    ("madre", "Luisa", "ArturoC"),
    ("padre", "Sacarias", "Zenón"),
    ("madre", "Luisa", "Zenón"),
    ("padre", "Sacarias", "Bernardo"),
    ("madre", "Luisa", "Bernardo"),
    ("padre", "Sacarias", "ArturoO"),
    ("madre", "Luisa", "ArturoO"),
)

# Generación 2 → Generación 3
kb.add_fact(
    # Familia Trinidad + ArturoC
    ("padre", "ArturoC", "Diego"),
    ("madre", "Trinidad", "Diego"),
    # Familia Vero + Zenón
    ("padre", "Zenón", "Antonio"),
    ("madre", "Vero", "Antonio"),
    # Familia Catalina + Bernardo
    ("padre", "Bernardo", "Isaac"),
    ("madre", "Catalina", "Isaac"),
    # Familia Emma + ArturoO
    ("padre", "ArturoO", "Karen"),
    ("madre", "Emma_h", "Karen"),
)

# -------------
# Reglas (Datalog-like)
# -------------

# progenitor(X,Y) :- padre(X,Y).
# progenitor(X,Y) :- madre(X,Y).
kb.add_rule(
    Rule(("progenitor", "?X", "?Y"), (("padre", "?X", "?Y"),), "progenitor_por_padre"),
    Rule(("progenitor", "?X", "?Y"), (("madre", "?X", "?Y"),), "progenitor_por_madre"),
)

# hijo/hija
kb.add_rule(
    Rule(("hijo", "?N", "?P"), (("hombre", "?N"), ("progenitor", "?P", "?N")), "hijo"),
    Rule(("hija", "?N", "?P"), (("mujer", "?N"), ("progenitor", "?P", "?N")), "hija"),
)

# abuelo/abuela
kb.add_rule(
    Rule(("abuelo", "?A", "?N"), (("hombre", "?A"), ("progenitor", "?A", "?P"), ("progenitor", "?P", "?N")), "abuelo"),
    Rule(("abuela", "?A", "?N"), (("mujer", "?A"), ("progenitor", "?A", "?P"), ("progenitor", "?P", "?N")), "abuela"),
)

# hermano/hermana: comparten un progenitor y no son la misma persona
kb.add_rule(
    Rule(("hermano", "?X", "?Y"),
         (("hombre", "?X"), ("progenitor", "?P", "?X"), ("progenitor", "?P", "?Y"), ("neq", "?X", "?Y")),
         "hermano"),
    Rule(("hermana", "?X", "?Y"),
         (("mujer", "?X"), ("progenitor", "?P", "?X"), ("progenitor", "?P", "?Y"), ("neq", "?X", "?Y")),
         "hermana"),
)

# hermanxs genérico (para usar en primos)
kb.add_rule(
    Rule(("hermanxs", "?X", "?Y"), (("hermano", "?X", "?Y"),), "hermanxs_por_hermano"),
    Rule(("hermanxs", "?X", "?Y"), (("hermana", "?X", "?Y"),), "hermanxs_por_hermana"),
)

# tío/tía: hermano/a de un progenitor
kb.add_rule(
    Rule(("tio", "?T", "?S"), (("hombre", "?T"), ("progenitor", "?P", "?S"), ("hermanxs", "?T", "?P")), "tio"),
    Rule(("tia", "?T", "?S"), (("mujer", "?T"), ("progenitor", "?P", "?S"), ("hermanxs", "?T", "?P")), "tia"),
)

# primo/prima: hijos de progenitores que son hermanxs
kb.add_rule(
    Rule(("primo", "?X", "?Y"),
         (("hombre", "?X"), ("progenitor", "?PX", "?X"), ("progenitor", "?PY", "?Y"), ("hermanxs", "?PX", "?PY")),
         "primo"),
    Rule(("prima", "?X", "?Y"),
         (("mujer", "?X"), ("progenitor", "?PX", "?X"), ("progenitor", "?PY", "?Y"), ("hermanxs", "?PX", "?PY")),
         "prima"),
)

# antepasado: clausuras de progenitor
kb.add_rule(
    Rule(("antepasado", "?A", "?N"), (("progenitor", "?A", "?N"),), "antepasado_base"),
    Rule(("antepasado", "?A", "?N"), (("progenitor", "?A", "?X"), ("antepasado", "?X", "?N")), "antepasado_rec"),
)

# -------------------------
# Ejemplos de consulta
# -------------------------

def mostrar(titulo, soluciones):
    print("\n" + titulo)
    if not soluciones:
        print("  (sin soluciones)")
        return
    for i, s in enumerate(soluciones, 1):
        asign = ", ".join(f"{k} = {v}" for k, v in s.items())
        print(f"  {i:>2}. {asign}")

if __name__ == "__main__":
    # ¿Quiénes son abuelos de Diego?
    mostrar("Abuelos de Diego:", kb.ask(("abuelo", "?A", "Diego")))
    # ¿Quiénes son abuelas de Karen?
    mostrar("Abuelas de Karen:", kb.ask(("abuela", "?A", "Karen")))
    # Hermanos de Diego (no tiene hermanos)
    mostrar("Hermanos varones de Diego:", kb.ask(("hermano", "?H", "Diego")))
    # Hermanas de Antonio (no tiene hermanas)
    mostrar("Hermanas de Antonio:", kb.ask(("hermana", "?H", "Antonio")))
    # Tíos/tías de Isaac
    mostrar("Tíos de Isaac:", kb.ask(("tio", "?T", "Isaac")))
    mostrar("Tías de Isaac:", kb.ask(("tia", "?T", "Isaac")))
    # Primos de Diego
    mostrar("Primos de Diego:", kb.ask(("primo", "?P", "Diego")))
    mostrar("Primas de Diego:", kb.ask(("prima", "?P", "Diego")))
    # Todos los antepasados de Antonio
    mostrar("Antepasados de Antonio:", kb.ask(("antepasado", "?A", "Antonio")))
    # Listar todas las parejas progenitor-hijo
    mostrar("Progenitor y descendiente:", kb.ask(("progenitor", "?P", "?N")))
