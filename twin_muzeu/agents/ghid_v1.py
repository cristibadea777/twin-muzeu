# agents/ghid_v1.py
# Ghid v1 — Agent Q&A simplu pe colecția MINAC
# Laboratorul 1 — MVMOD.2.1.02 | Universitatea Ovidius Constanța

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

# Importăm din config.py (furnizat de instructor).
# llm(prompt, system, temperature, max_tokens) → str
# Providerul (Groq / Ollama) este gestionat acolo — nu ne ocupăm de el aici.
from config import llm

# ─────────────────────────────────────────────────────────────────────────────
# ÎNCĂRCARE DATE
# ─────────────────────────────────────────────────────────────────────────────

# Path-ul spre rădăcina proiectului twin_muzeu/.
# __file__ este calea spre ghid_v1.py (aflat în agents/).
# .parent      : agents/
# .parent.parent : twin_muzeu/
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "date"


def _load_json(filename: str) -> list[dict]:
    """
    Citește un fișier JSON din folderul date/ și returnează conținutul ca listă.
    Folosim encoding utf-8 pentru că fișierele conțin diacritice românești.
    """
    filepath = DATA_DIR / filename
    with open(filepath, encoding="utf-8") as f:
        return json.load(f)


# Încărcăm catalogul o singură dată când modulul este importat.
# Variabilele cu majuscule sunt convenție Python pentru constante globale.
ARTIFACTS: list[dict] = _load_json("artefacte.json")
BUILDINGS: list[dict] = _load_json("cladiri.json")

print(f"[ghid_v1] Catalog încărcat: {len(ARTIFACTS)} artefacte, {len(BUILDINGS)} clădiri.")


# ─────────────────────────────────────────────────────────────────────────────
# FUNCȚIE DE CĂUTARE
# ─────────────────────────────────────────────────────────────────────────────

def search_catalog(query: str) -> list[dict]:
    """
    Caută artefacte în catalog după un termen de căutare.

    Caută case-insensitive în câmpurile:
      denumire, descriere, cultura, provenienta, tip, subtip, sala, perioada, material.

    Returnează lista de artefacte (dict) care conțin termenul în cel puțin un câmp.
    Returnează listă goală dacă nu găsește nimic.

    """
    query_lower = query.lower()

    # Câmpurile din artefacte.json în care căutăm
    search_fields = [
        "denumire", "descriere", "cultura", "provenienta",
        "tip", "subtip", "sala", "perioada", "material",
    ]

    results = []
    for artifact in ARTIFACTS:
        for field in search_fields:
            # Convertim valoarea câmpului la string (unele câmpuri pot fi None)
            value = str(artifact.get(field, "")).lower()
            if query_lower in value:
                results.append(artifact)
                break  # găsit în acest artefact ; trecem la următorul (evităm duplicate)

    return results


# ─────────────────────────────────────────────────────────────────────────────
# FUNCȚIE AUXILIARĂ: formatare artefact
# ─────────────────────────────────────────────────────────────────────────────

def _format_artifact(artifact: dict) -> str:
    """
    Formatează un artefact ca text structurat pentru contextul LLM-ului.
    Include ID-ul pentru a permite citarea în răspuns, ex: [ARH-001].
    """
    return (
        f"[{artifact['id']}] {artifact['denumire']}\n"
        f"  Tip: {artifact['tip']} / {artifact.get('subtip', '—')}\n"
        f"  Perioadă: {artifact['perioada']} | Cultură: {artifact['cultura']}\n"
        f"  Proveniență: {artifact['provenienta']} | Material: {artifact['material']}\n"
        f"  Stare: {artifact['stare']} | Sala: {artifact['sala']}\n"
        f"  Descriere: {artifact.get('descriere', '—')}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# AGENTUL Q&A PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

def answer_question(question: str) -> str:
    """
    Agentul Q&A al ghidului MINAC.

    Pași:
    1. Extrage cuvintele cheie din întrebare (ignoră cuvintele scurte < 4 litere).
    2. Caută artefacte relevante cu search_catalog pentru fiecare cuvânt cheie.
    3. Construiește un context text din artefactele găsite (maxim 5).
    4. Apelează llm() cu întrebarea și contextul.
    5. Returnează răspunsul LLM-ului (string).

    Dacă nu găsește nicio potrivire în catalog, apelează LLM-ul fără context
    specific — acesta va răspunde din cunoștințele generale despre MINAC.
    """
    # Pas 1: extragere cuvinte cheie (eliminăm cuvintele scurte ca "ce", "are", "din")
    keywords = [w.strip("?!.,") for w in question.lower().split() if len(w.strip("?!.,")) > 3]

    # Pas 2: căutare artefacte relevante (combinăm rezultatele, fără duplicate)
    found_artifacts: list[dict] = []
    seen_ids: set[str] = set()

    for keyword in keywords:
        for artifact in search_catalog(keyword):
            if artifact["id"] not in seen_ids:
                found_artifacts.append(artifact)
                seen_ids.add(artifact["id"])

    # Pas 3 + 4 + 5: construire context și apel LLM
    if found_artifacts:
        # Limităm la maxim 5 artefacte — mai multe ar crește costul și latența
        context_items = found_artifacts[:5]
        context = "\n\n".join(_format_artifact(a) for a in context_items)

        system_prompt = (
            "Ești ghidul digital al Muzeului de Istorie Națională și Arheologie Constanța (MINAC). "
            "Răspunzi în română, cu detalii precise bazate pe colecția muzeului. "
            "Când menționezi un artefact specific, include ID-ul său între paranteze drepte, ex: [ARH-001]. "
            "Fii prietenos, educativ și concis."
        )

        user_prompt = (
            f"Întrebare: {question}\n\n"
            f"Artefacte relevante din colecția MINAC:\n"
            f"{context}\n\n"
            f"Răspunde la întrebare bazându-te pe informațiile de mai sus. "
            f"Dacă informațiile nu acoperă complet întrebarea, completează cu cunoștințe generale."
        )
    else:
        # Nicio potrivire în catalog  răspuns general despre MINAC
        system_prompt = (
            "Ești ghidul digital al Muzeului de Istorie Națională și Arheologie Constanța (MINAC). "
            "Răspunzi în română despre istoria și patrimoniul cultural al Dobrogei. "
            "Fii prietenos, educativ și concis."
        )
        user_prompt = question

    return llm(user_prompt, system=system_prompt, temperature=0.3)


# ─────────────────────────────────────────────────────────────────────────────
# LOOP CONVERSATIONAL
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "=" * 58)
    print("  Bun venit la Ghidul Digital MINAC — Versiunea 1")
    print("  Muzeul de Istorie Națională și Arheologie Constanța")
    print("=" * 58)
    print("  Tastați 'exit' sau 'ieși' pentru a închide.\n")

    while True:
        try:
            question = input("Întrebare: ").strip()
        except (EOFError, KeyboardInterrupt):
            # Ctrl+C sau Ctrl+D : ieșim elegant
            print("\nLa revedere!")
            break

        if not question:
            # Utilizatorul a apăsat Enter fără să scrie nimic
            continue

        if question.lower() in ("exit", "iesi", "quit", "q"):
            print("Vă mulțumim că ați vizitat Ghidul Digital MINAC. La revedere!")
            break

        print("\nCaut în colecție...", end="", flush=True)
        answer = answer_question(question)
        print(f"\n\nGhid MINAC: {answer}\n")
        print("-" * 58)

