# Laboratorul 2 — MVMOD.2.1.02 | Universitatea Ovidius Constanța

# ============================================================
# TEMA 2 – GHID MUZEAL CU AGENT REACTIV ȘI AGENT LLM
# ============================================================
#
# SCOPUL TEMEI:
# Construirea și compararea a două tipuri de agenți:
# 1. Agent reactiv – folosește reguli if-elif, fără AI.
# 2. Agent LLM – folosește modelul Groq pentru întrebări complexe.
#
# Programul folosește catalogul de artefacte MINAC din laboratorul
# anterior (ghid_v1.py).
#
# ============================================================
# CONECTAREA LA PROIECT ȘI LA GROQ
# ============================================================
#
# - Stabilim căile către folderele proiectului.
# - Importăm din ghid_v1.py catalogul și funcțiile de căutare.
# - Importăm funcția llm() din config.py.
# - config.py gestionează conexiunea cu Groq și modelul utilizat.
#
# ============================================================
# FUNCȚII PENTRU CLASIFICAREA ISTORICĂ
# ============================================================
#
# _roman_to_int()
# Transformă numerele romane în numere întregi.
#
# _century_and_era()
# Extrage secolul și era istorică din perioada unui artefact.
#
# EPOCI
# Tabel cu culturile, intervalele de ani și etichetele epocilor.
#
# classify_artifact_initial()
# Reprezintă clasificatorul inițial, bazat pe reguli if-elif.
# Este folosit pentru a compara rezultatele.
#
# classify_artifact()
# Clasifică artefactele folosind tabelul EPOCI.
# Transformă secolul într-un an aproximativ și caută
# primul interval potrivit din tabel.
#
# compare_classifications()
# Compară clasificarea inițială cu cea bazată pe tabel
# și afișează artefactele care au primit alte etichete.
#
# classify_full_collection()
# Aplică clasificarea tuturor artefactelor din catalog
# și calculează distribuția pe epoci.
#
# print_collection_distribution()
# Afișează numărul de artefacte din fiecare epocă.
#
# ============================================================
# AGENTUL REACTIV
# ============================================================
#
# reactive_guide()
# Răspunde la întrebări folosind reguli if-elif și catalogul.
# Nu folosește LLM, deci răspunsurile sunt rapide și predictibile.
#
# Poate număra și lista artefacte după tip, cultură sau sală,
# precum și clasifica artefacte după ID.
#
# Pentru Tema 2 am adăugat reguli de listare pentru:
# - obiecte din sticlă;
# - bijuterii.
#
# ============================================================
# AGENTUL LLM
# ============================================================
#
# llm_guide()
# Gestionează întrebările care necesită explicații și interpretare.
#
# Pașii de funcționare:
# 1. Extrage cuvintele-cheie din întrebare.
# 2. Caută artefacte relevante în catalog.
# 3. Construiește un context cu informațiile găsite.
# 4. Adaugă clasificarea istorică a artefactelor.
# 5. Trimite întrebarea și contextul către Groq prin llm().
# 6. Returnează răspunsul generat de model.
#
# ============================================================
# COMPARAREA CELOR DOI AGENȚI
# ============================================================
#
# compare_agents()
# Trimite aceleași întrebări către agentul reactiv și agentul LLM.
# Măsoară timpul de răspuns pentru fiecare și afișează rezultatele.
#
# ============================================================
# RULAREA PROGRAMULUI
# ============================================================
#
# La pornirea programului:
# 1. Se afișează distribuția artefactelor pe epoci.
# 2. Se compară clasificatorul inițial cu tabelul EPOCI.
# 3. Se pregătesc întrebările de test.
# 4. Ambii agenți răspund la aceleași întrebări.
# 5. Se afișează timpii și comparația rezultatelor.
# 6. Se afișează concluziile și răspunsurile la întrebările
#    de reflecție.
#
# ============================================================
# MODIFICĂRI REALIZATE PENTRU TEMĂ
# ============================================================
#
# EXERCIȚIUL 1:
# - Am introdus tabelul EPOCI pentru periodizarea istorică.
# - Am implementat clasificarea pe baza intervalelor de ani.
# - Am păstrat clasificatorul inițial pentru comparație.
# - Am adăugat funcția compare_classifications().
# - Am adăugat răspunsurile la întrebările de reflecție.
#
# EXERCIȚIUL 2:
# - Am adăugat în reactive_guide() regula pentru listarea
#   obiectelor din sticlă și a bijuteriilor.
# - Am adăugat întrebarea despre obiectele din sticlă
#   în lista de întrebări de test.
#
# ============================================================

import re
import sys
import time
from pathlib import Path
from collections import Counter
from typing import Optional

# Adăugăm în sys.path folderele necesare pentru importuri.
# Path(__file__).resolve().parents[2] → folderul principal al proiectului
# PROJECT_DIR / "twin_muzeu"          → folderul twin_muzeu/
# PROJECT_DIR / "twin_muzeu/agents"   → folderul agents/ (pentru ghid_v1.py)
#
# Astfel, Tema02.py poate importa:
# - search_catalog, ARTIFACTS, BUILDINGS din ghid_v1.py
# - llm din config.py

PROJECT_DIR = Path(__file__).resolve().parents[2] / "twin_muzeu"

sys.path.insert(0, str(PROJECT_DIR / "agents"))
sys.path.insert(0, str(PROJECT_DIR))


# Importăm datele și funcțiile din laboratorul anterior
from ghid_v1 import search_catalog, ARTIFACTS, BUILDINGS, _format_artifact

# Importăm funcția llm() din config (providerul e configurat acolo)
from config import llm

print("[ghid_v2] Module încărcate din ghid_v1 și config.")


# ─────────────────────────────────────────────────────────────────────────────
# AGENT REACTIV — CLASIFICARE ARTEFACTE
# ─────────────────────────────────────────────────────────────────────────────

ROMAN_NUMERALS = {"i": 1, "v": 5, "x": 10, "l": 50}


def _roman_to_int(numeral: str) -> int:
    """Convertește un numeral roman scris cu litere mici (ex. 'xiv') în întreg."""
    total = 0
    for i, ch in enumerate(numeral):
        value = ROMAN_NUMERALS[ch]
        # O cifră urmată de una mai mare se scade (ex. IV = 5 - 1)
        if i + 1 < len(numeral) and ROMAN_NUMERALS[numeral[i + 1]] > value:
            total -= value
        else:
            total += value
    return total


def _century_and_era(perioada: str) -> Optional[tuple[int, str]]:
    """
    Extrage primul secol și era din câmpul 'perioada' al catalogului.

    Catalogul MINAC folosește notația a.Chr. / p.Chr.:
        "sec. II-III p.Chr."               → (2, "p.Chr.")
        "epoca clasică (sec. V-IV a.Chr.)" → (5, "a.Chr.")
        "18-19 d.Chr."                     → (1, "p.Chr.")   (ani, nu secole)

    Returnează None dacă nu recunoaște formatul.
    """
    p = perioada.lower()
    era = "a.Chr." if ("a.chr" in p or "î.hr" in p) else "p.Chr."

    # „sec.” urmat de un numeral roman ÎNTREG: \b oprește potrivirea la limita
    # cuvântului, deci „iv” nu este confundat cu „v”, iar „iii” nu e citit ca „i”
    match = re.search(r"sec\.?\s*([ivxl]+)\b", p)
    if match:
        return _roman_to_int(match.group(1)), era

    # Altfel căutăm un an (ex. „18-19 d.Chr.”) și calculăm secolul
    match = re.search(r"\b(\d{1,4})\b", p)
    if match:
        return int(match.group(1)) // 100 + 1, era

    return None

EPOCI = [
    # Epoca neolitică și epoca bronzului
    ("neolitic", -7000, -3500, "Preistorică — Neolitic"),
    ("bronz", -3500, -1200, "Preistorică — Epoca Bronzului"),

    # Epoca greacă
    ("greacă", -800, -480, "Greacă arhaică"),
    ("greacă", -480, -323, "Greacă clasică"),
    ("greacă", -323, -31, "Greacă elenistică"),

    # Epoca romano-bizantină și creștină
    ("bizantin", 284, 700, "Romano-bizantină"),
    ("creștin", 284, 700, "Romano-bizantină / paleocreștină"),

    # Epoca romană
    ("roman", -509, -27, "Romană republicană"),
    ("roman", -27, 284, "Romană imperială timpurie (Principat)"),
    ("roman", 284, 395, "Romană imperială târzie"),

    # Epoca geto-dacică
    ("dacică", -400, 200, "Geto-dacică"),
    ("getică", -400, 200, "Geto-dacică"),
]


def classify_artifact_initial(artifact: dict) -> str:
    cultura = artifact.get("cultura", "").lower()
    parsed = _century_and_era(artifact.get("perioada", ""))
    secol, era = parsed if parsed else (0, "")
    inainte_de_hristos = era == "a.Chr."

    if "neolitic" in cultura:
        return "Preistorică — Neolitic"

    elif "bronz" in cultura or (inainte_de_hristos and secol >= 10):
        return "Preistorică — Epoca Bronzului"

    elif "greacă" in cultura or "elenist" in cultura:
        if inainte_de_hristos and secol >= 5:
            return "Greacă arhaică/clasică (sec. VI–V a.Chr.)"
        elif inainte_de_hristos and secol >= 3:
            return "Greacă elenistică (sec. IV–III a.Chr.)"
        elif inainte_de_hristos and secol >= 1:
            return "Greacă târzie (sec. II–I a.Chr.)"
        else:
            return "Greacă (perioadă neprecizată)"

    elif "bizantin" in cultura or "creștin" in cultura:
        return "Romano-bizantină / paleocreștină (sec. IV–VI p.Chr.)"

    elif "roman" in cultura:
        if inainte_de_hristos:
            return "Romană republicană (sec. III–I a.Chr.)"
        elif 1 <= secol <= 2:
            return "Romană imperială timpurie (sec. I–II p.Chr.)"
        elif 3 <= secol <= 4:
            return "Romană imperială târzie (sec. III–IV p.Chr.)"
        elif secol >= 5:
            return "Romano-bizantină / paleocreștină (sec. IV–VI p.Chr.)"
        else:
            return "Romană (perioadă neprecizată)"

    elif "dacică" in cultura or "getică" in cultura:
        return "Geto-dacică (sec. IV a.Chr. – II p.Chr.)"

    else:
        return f"Neclasat (cultură: {artifact.get('cultura', '—')})"

def classify_artifact(artifact: dict) -> str:
    cultura = artifact.get("cultura", "").lower()
    perioada = artifact.get("perioada", "")

    # Extragem secolul și era istorică.
    parsed = _century_and_era(perioada)

    if parsed is None:
        return "Neclasat"

    secol, era = parsed

    # Calculăm anul aproximativ, folosind mijlocul secolului.
    if era == "p.Chr.":
        an = (secol - 1) * 100 + 50
    else:
        an = -(secol * 100) + 50

    # Căutăm prima regulă potrivită din tabel.
    for cultura_tabel, an_start, an_sfarsit, eticheta in EPOCI:
        if cultura_tabel in cultura and an_start <= an < an_sfarsit:
            return eticheta

    return "Neclasat"

def compare_classifications():
    print("\n=== COMPARAȚIE: IF-ELIF vs. TABEL EPOCI ===")

    changed = 0

    for artifact in ARTIFACTS:
        initial = classify_artifact_initial(artifact)
        new = classify_artifact(artifact)

        if initial != new:
            changed += 1

            print(f"\n[{artifact['id']}] {artifact['denumire']}")
            print(f"  Clasificare inițială: {initial}")
            print(f"  Clasificare cu EPOCI: {new}")

    print("\n=== REZUMAT ===")
    print(f"Total artefacte: {len(ARTIFACTS)}")
    print(f"Artefacte cu eticheta schimbată: {changed}")
    print(f"Artefacte cu aceeași etichetă: {len(ARTIFACTS) - changed}")


def classify_full_collection() -> dict[str, int]:
    """
    Clasifică toate artefactele din catalog și returnează distribuția pe epoci.
    Cheile sunt etichetele epocilor, valorile sunt numărul de artefacte.
    """
    epochs = [classify_artifact(a) for a in ARTIFACTS]
    return dict(Counter(epochs))


def print_collection_distribution() -> None:
    """Afișează distribuția colecției MINAC pe epoci istorice."""
    distribution = classify_full_collection()
    print("\n=== Distribuția colecției MINAC pe epoci istorice ===")
    for epoch, count in sorted(distribution.items(), key=lambda x: -x[1]):
        bar = "█" * count
        print(f"  {epoch:<54} {bar} ({count})")
    print()


# ─────────────────────────────────────────────────────────────────────────────
# AGENT REACTIV — GHID CU REGULI
# ─────────────────────────────────────────────────────────────────────────────

def reactive_guide(question: str) -> str:
    """
    Agent reactiv pentru ghidul muzeal.
    Gestionează întrebările frecvente și structurate cu if-elif.
    Nu apelează LLM — răspunde instant, 100% predictibil, offline.

    Tipuri de întrebări gestionate:
    - "câte artefacte [tip]" → numără după tip
    - "artefacte grecești / romane / dacice" → filtrează după cultură
    - "din sala [X]" → filtrează după sală
    - "ceramică / monede / bronz" → listează după tip
    - "clasifică [ID]" → clasifică un artefact specific după ID
    """
    q = question.lower().strip()

    # ── Câte artefacte total ──────────────────────────────────────────────────
    if "câte artefacte" in q and "total" in q:
        return f"Colecția MINAC conține {len(ARTIFACTS)} artefacte catalogate."

    # ── Câte artefacte de un tip specific ────────────────────────────────────
    elif "câte" in q:
        tip_map = {
            "ceramică": "ceramica",
            "ceramica": "ceramica",
            "monedă": "moneda",
            "monede": "moneda",
            "moneda": "moneda",
            "bronz": "bronz",
            "inscripție": "inscriptie",
            "inscriptie": "inscriptie",
            "sticlă": "sticla",
            "sticla": "sticla",
            "piatră": "piatra",
            "piatra": "piatra",
            "bijuterie": "bijuterie",
        }
        for keyword, tip_value in tip_map.items():
            if keyword in q:
                count = sum(1 for a in ARTIFACTS if a.get("tip", "").lower() == tip_value)
                if count > 0:
                    return f"Există {count} artefacte de tip '{tip_value}' în colecție."
                return f"Nu s-au găsit artefacte de tip '{tip_value}' în catalog."
        return (
            "Nu am identificat tipul. Puteți întreba despre: "
            "ceramică, monede, bronz, inscripție, sticlă, piatră, bijuterie."
        )

    # ── Artefacte grecești / elenistice ──────────────────────────────────────
    elif "greacă" in q or "elenist" in q or "grecești" in q:
        results = [
            a for a in ARTIFACTS
            if "elenist" in a.get("cultura", "").lower()
            or "greacă" in a.get("cultura", "").lower()
        ]
        if results:
            lines = [f"  [{a['id']}] {a['denumire']} ({a['perioada']})" for a in results]
            return (
                f"Artefacte din epoca greacă/elenistică ({len(results)} piese):\n"
                + "\n".join(lines)
            )
        return "Nu am găsit artefacte grecești în catalog."

    # ── Artefacte romane ──────────────────────────────────────────────────────
    elif "romană" in q or "roman" in q or "romane" in q:
        results = [
            a for a in ARTIFACTS
            if "roman" in a.get("cultura", "").lower()
        ]
        if results:
            lines = [f"  [{a['id']}] {a['denumire']} ({a['perioada']})" for a in results]
            return (
                f"Artefacte din epoca romană ({len(results)} piese):\n"
                + "\n".join(lines)
            )
        return "Nu am găsit artefacte romane în catalog."

    # ── Artefacte geto-dacice ─────────────────────────────────────────────────
    elif "dacică" in q or "geto" in q or "dacice" in q:
        results = [
            a for a in ARTIFACTS
            if "dacică" in a.get("cultura", "").lower()
            or "geto" in a.get("cultura", "").lower()
        ]
        if results:
            lines = [f"  [{a['id']}] {a['denumire']} ({a['provenienta']})" for a in results]
            return (
                f"Artefacte geto-dacice ({len(results)} piese):\n"
                + "\n".join(lines)
            )
        return "Nu am găsit artefacte geto-dacice în catalog."

    # ── Artefacte dintr-o sală ────────────────────────────────────────────────
    elif "sala" in q or "sală" in q:
        # Extragem toate sălile unice din catalog
        all_rooms = set(a.get("sala", "") for a in ARTIFACTS if a.get("sala"))
        for room in all_rooms:
            if room.lower() in q:
                results = [a for a in ARTIFACTS if a.get("sala", "") == room]
                lines = [f"  [{a['id']}] {a['denumire']}" for a in results]
                return (
                    f"Sala '{room}' ({len(results)} artefacte):\n"
                    + "\n".join(lines)
                )
        # Nu am identificat sala → listăm sălile disponibile
        rooms_list = ", ".join(sorted(all_rooms))
        return f"Nu am identificat sala. Săli disponibile: {rooms_list}."

    # ── Listare ceramică ──────────────────────────────────────────────────────
    elif "ceramică" in q or "ceramica" in q:
        results = [a for a in ARTIFACTS if a.get("tip", "") == "ceramica"]
        lines = [f"  [{a['id']}] {a['denumire']} | {a['cultura']}" for a in results]
        return f"Ceramică în colecție ({len(results)} piese):\n" + "\n".join(lines)

    # ── Listare monede ────────────────────────────────────────────────────────
    elif "monedă" in q or "monede" in q or "moneda" in q:
        results = [a for a in ARTIFACTS if a.get("tip", "") == "moneda"]
        lines = [f"  [{a['id']}] {a['denumire']} | {a['perioada']}" for a in results]
        return f"Monede în colecție ({len(results)} piese):\n" + "\n".join(lines)

    # ── Listare sticlă și bijuterii ────────────────────────────────────────
    elif "sticlă" in q or "sticla" in q:
        results = [a for a in ARTIFACTS if a.get("tip", "") == "sticla"]
        lines = [f"  [{a['id']}] {a['denumire']} | {a['cultura']}" for a in results]
        return f"Obiecte din sticlă ({len(results)} piese):\n" + "\n".join(lines)

    elif "bijuterie" in q or "bijuterii" in q:
        results = [a for a in ARTIFACTS if a.get("tip", "") == "bijuterie"]
        lines = [f"  [{a['id']}] {a['denumire']} | {a['cultura']}" for a in results]
        return f"Bijuterii în colecție ({len(results)} piese):\n" + "\n".join(lines)

    # ── Clasificare artefact după ID ──────────────────────────────────────────
    elif "clasifică" in q or "clasifica" in q or "epocă" in q:
        # Căutăm un ID în forma XXX-NNN în întrebare
        match = re.search(r"[A-Z]{2,4}-\d{3}", question.upper())
        if match:
            artifact_id = match.group()
            artifact = next((a for a in ARTIFACTS if a["id"] == artifact_id), None)
            if artifact:
                epoch = classify_artifact(artifact)
                return (
                    f"Artefactul [{artifact_id}] {artifact['denumire']} "
                    f"aparține epocii: {epoch}."
                )
            return f"Nu am găsit artefactul cu ID-ul {artifact_id}."
        # Fără ID explicit → clasificăm toate și afișăm distribuția
        print_collection_distribution()
        return "Distribuția pe epoci a fost afișată mai sus."

    # ── Fallback ──────────────────────────────────────────────────────────────
    else:
        return (
            "Agent reactiv: nu recunosc această întrebare.\n"
            "Pot răspunde la:\n"
            "  • 'câte artefacte [tip]' sau 'câte artefacte total'\n"
            "  • 'artefacte grecești / romane / dacice'\n"
            "  • 'artefacte din sala [Sala Greacă / Sala Romană / ...]'\n"
            "  • 'ceramică' / 'monede'\n"
            "  • 'clasifică [ID]' sau 'clasifică colecția'"
        )


# ─────────────────────────────────────────────────────────────────────────────
# AGENT LLM — RĂSPUNSURI NUANȚATE
# ─────────────────────────────────────────────────────────────────────────────

def llm_guide(question: str) -> str:
    """
    Agent LLM pentru ghidul muzeal.

    Caută artefacte relevante în catalog, adaugă clasificarea epocii
    pentru fiecare artefact găsit, și apelează LLM-ul cu contextul complet.

    Spre deosebire de agentul reactiv, poate gestiona:
    - întrebări în limbaj natural fără cuvinte cheie exacte
    - comparații între artefacte
    - întrebări despre semnificația istorică
    - contexte culturale complexe
    """
    # Extragere cuvinte cheie
    keywords = [w.strip("?!.,") for w in question.lower().split() if len(w.strip("?!.,")) > 3]

    # Căutare artefacte relevante
    found_artifacts: list[dict] = []
    seen_ids: set[str] = set()
    for keyword in keywords:
        for artifact in search_catalog(keyword):
            if artifact["id"] not in seen_ids:
                found_artifacts.append(artifact)
                seen_ids.add(artifact["id"])

    # Construire context cu clasificare epocă adăugată
    if found_artifacts:
        context_parts = []
        for a in found_artifacts[:5]:
            epoch = classify_artifact(a)
            # Adăugăm clasificarea epocii la descrierea standard
            context_parts.append(
                f"{_format_artifact(a)}\n"
                f"  Clasificare epocă: {epoch}"
            )
        context = "\n\n".join(context_parts)

        user_prompt = (
            f"Întrebare: {question}\n\n"
            f"Artefacte relevante din colecția MINAC:\n{context}\n\n"
            f"Răspunde detaliat la întrebare. Menționează epoca istorică și semnificația culturală."
        )
    else:
        # Nicio potrivire → răspuns general
        user_prompt = question

    system = (
        "Ești un arheolog și ghid muzeal la MINAC Constanța. "
        "Răspunzi în română cu detalii despre epocile istorice ale Dobrogei: "
        "greacă, romană, romano-bizantină, geto-dacică. "
        "Când menționezi artefacte specifice, citezi ID-ul lor: [ARH-001]."
    )

    return llm(user_prompt, system=system, temperature=0.3)


# ─────────────────────────────────────────────────────────────────────────────
# COMPARAȚIE SISTEMATICĂ
# ─────────────────────────────────────────────────────────────────────────────

def compare_agents(questions: list[str]) -> None:
    """
    Rulează ambii agenți pe aceleași întrebări și afișează comparația.
    Măsoară și înregistrează timpul de răspuns în milisecunde.
    """
    print("\n" + "=" * 72)
    print("  COMPARAȚIE: Agent Reactiv vs. Agent LLM pe catalogul MINAC")
    print("=" * 72)

    for i, q in enumerate(questions, 1):
        print(f"\n[{i}] ÎNTREBARE: {q}")
        print("-" * 72)

        # Agent reactiv — fără LLM, fără rețea
        t0 = time.perf_counter()
        r_answer = reactive_guide(q)
        r_time = (time.perf_counter() - t0) * 1000
        print(f"REACTIV ({r_time:.1f} ms):")
        for line in r_answer.splitlines():
            print(f"  {line}")

        # Agent LLM — cu apel Groq/Ollama
        t0 = time.perf_counter()
        l_answer = llm_guide(q)
        l_time = (time.perf_counter() - t0) * 1000
        print(f"\nLLM ({l_time:.0f} ms):")
        for line in l_answer.splitlines():
            print(f"  {line}")

        print()


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # 1. Afișăm distribuția colecției pe epoci (agentul reactiv clasifică totul)
    print_collection_distribution()

    #verifică automat fiecare artefact și afișează numai cazurile în care eticheta s-a schimbat.
    compare_classifications()

    # 2. Comparăm agenții pe 5 întrebări reprezentative
    test_questions = [
        "Câte monede există în colecție?",
        "Ce artefacte grecești sunt la muzeu?",
        "Ce știi despre ceramica romană din Tomis?",
        "Care este semnificația inscripțiilor latine din colecție?",
        "Compară amforele grecești cu vasele romane — ce diferențe există?",
        "Ce obiecte din sticlă are muzeul?",
    ]

    compare_agents(test_questions)

    # 3. Concluzie
    print("=" * 72)
    print("CONCLUZIE — Când să folosim fiecare abordare:\n")
    print("  Agent REACTIV:")
    print("    + Timp răspuns: < 1 ms (instant)")
    print("    + Predictibil 100% — același input → același output")
    print("    + Fără cost, funcționează offline")
    print("    - Reguli fixe, nu se adaptează la formulări noi")
    print("    - Nu poate explica sau compara, nu înțelege context\n")
    print("  Agent LLM:")
    print("    + Înțelege limbaj natural, comparații, context cultural")
    print("    + Poate răspunde la orice întrebare, inclusiv neprevăzute")
    print("    + Explică și nuanțează")
    print("    - Timp răspuns: 1–5 secunde")
    print("    - Cost API (gratuit pe Groq, cu limite zilnice)")
    print("    - Răspunsuri pot varia ușor între rulări\n")
    print("  RECOMANDAT — Agent HIBRID:")
    print("    Reactiv pentru întrebări simple și frecvente (rapid, sigur).")
    print("    LLM pentru întrebări complexe, comparative sau neprevăzute.")
    print("=" * 72)

    print("\n=== RĂSPUNSURI LA ÎNTREBĂRILE DE REFLECȚIE ===")

    print("""
    1. Cine ar trebui să poată corecta tabelul EPOCI?

    Programatorul trebuie să modifice tabelul, după ce se informează și verifică datele istorice din surse sigure. El este responsabil de modificarea codului și a regulilor din program.

    2. Ce avantaj are tabelul față de lanțul de if-uri?

    Tabelul este mai simplu de modificat și organizat. Dacă trebuie schimbată o perioadă istorică, programatorul modifică doar valorile din tabel, fără să schimbe întreaga funcție.

    """)
