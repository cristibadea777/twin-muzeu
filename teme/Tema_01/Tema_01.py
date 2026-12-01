# E01 - Agent conversational cu memorie
# Chat cu istoric limitat la ultimele N schimburi si export in JSON.
# Rulare (din folderul twin_muzeu/): uv run agents/E01_scaffold.py

import sys
import json
from pathlib import Path
from datetime import datetime


def _gaseste_config():
    # Cauta config.py urcand prin folderele parinte
    for folder in Path(__file__).resolve().parents:
        for candidat in (folder, folder / "twin_muzeu"):
            if (candidat / "config.py").exists():
                return candidat
    raise FileNotFoundError("Nu am gasit config.py.")


sys.path.insert(0, str(_gaseste_config()))
from config import client, MODEL_TEXT


class ConversationMemory:
    def __init__(self, max_turns=5):
        self.max_turns = max_turns
        self.turns = []      # ce vede modelul (doar ultimele schimburi)
        self.all_turns = []  # tot ce s-a vorbit, pentru save

    def add(self, user_msg, assistant_msg):
        schimb = {"user": user_msg, "assistant": assistant_msg}
        self.all_turns.append(schimb)
        self.turns.append(schimb)
        if len(self.turns) > self.max_turns:
            self.turns = self.turns[-self.max_turns:]

    def get_history(self):
        history = []
        for schimb in self.turns:
            history.append({"role": "user", "content": schimb["user"]})
            history.append({"role": "assistant", "content": schimb["assistant"]})
        return history

    def save_to_file(self):
        if not self.all_turns:
            return None
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"conversatie_{timestamp}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.all_turns, f, ensure_ascii=False, indent=4)
        return filename

    def reset(self):
        self.turns.clear()
        self.all_turns.clear()


class GhidAgent:
    def __init__(self):
        self.memory = ConversationMemory()
        self.system = (
            "Esti ghidul unui muzeu de istorie si arheologie. "
            "Raspunzi in romana, pe un ton cald si natural, ca intr-o discutie cu un vizitator. "
            "Fii scurt si clar, fara liste lungi. "
            "Daca nu stii ceva, spune-o deschis in loc sa ghicesti."
        )

    def respond(self, user_input):
        messages = [{"role": "system", "content": self.system}]
        messages += self.memory.get_history()
        messages.append({"role": "user", "content": user_input})

        try:
            resp = client.chat.completions.create(
                model=MODEL_TEXT,
                messages=messages,
                temperature=0.7,
                max_tokens=2048,  # modelul consuma tokeni si pentru "gandit"
            )
        except Exception as e:
            return None, f"Nu am putut contacta modelul: {e}"

        text = (resp.choices[0].message.content or "").strip()
        if not text:
            return None, "Modelul a dat un raspuns gol. Mai incearca o data."

        # Salvam in memorie doar daca avem un raspuns bun
        self.memory.add(user_input, text)
        return text, None

    def run(self):
        print("\n=== Ghidul virtual al muzeului ===")
        print("  save  - salveaza conversatia in JSON")
        print("  reset - conversatie noua")
        print("  exit  - inchide programul\n")

        while True:
            try:
                user_input = input("Tu: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nLa revedere!")
                break

            comanda = user_input.lower()

            if comanda == "exit":
                print("La revedere!")
                break
            elif comanda == "save":
                filename = self.memory.save_to_file()
                if filename:
                    print(f"Conversatia a fost salvata in {filename}")
                else:
                    print("Nu e nimic de salvat inca.")
            elif comanda == "reset":
                self.memory.reset()
                print("Memoria a fost golita. Incepem de la zero.")
            elif user_input == "":
                continue
            else:
                text, eroare = self.respond(user_input)
                print("Ghid:", text if text else eroare)


if __name__ == "__main__":
    GhidAgent().run()