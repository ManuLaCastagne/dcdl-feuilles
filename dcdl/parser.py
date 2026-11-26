import re
import unicodedata
from .models import Draw, DrawType


def normalize_letters(s: str) -> str:
    s = s.replace("œ", "oe").replace("Œ", "OE")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return "".join(c for c in s.upper() if c.isalpha())


def _strip_numbering(line: str) -> str:
    # Accepte 1) ..., 1. ..., 1 - ...
    return re.sub(r"^\s*\d+\s*(?:\)|\.|-)\s*", "", line.strip())


def parse_line(line: str) -> Draw | None:
    original = line.strip()
    if not original:
        return None

    brut = original.replace("\xa0", " ")

    # Nombre quelconque de plaques et cible entière positive.
    compte = r"(\d+(?:(?:\s+|\s*-\s*)\d+)*)\s*[/=:\-]\s*(\d+)"

    # Essaie d'abord la ligne brute.
    m = re.fullmatch(compte, brut)
    line = _strip_numbering(brut)

    if not m:
        m = re.fullmatch(compte, line)

    if not m:
        # Compatibilité avec les anciens fichiers :
        # 6 plaques suivies d'une cible à 3 chiffres.
        m = re.fullmatch(
            r"(\d+(?:\s+\d+){5})\s+(\d{3})",
            line,
        )

    if m:
        plaques = re.findall(r"\d+", m.group(1))
        cible = int(m.group(2))

        if cible < 1:
            return None

        return Draw(
            original,
            DrawType.NUMBERS,
            plaques,
            cible,
        )

    candidate = line.split(" = ", 1)[-1] if " = " in line else line
    letters = normalize_letters(candidate)

    if 2 <= len(letters) <= 11:
        return Draw(original, DrawType.LETTERS, list(letters))

    return None


def parse_manual(text: str) -> list[Draw]:
    return [d for line in text.splitlines() if (d := parse_line(line))]


def parse_rajouts(text: str) -> list[Draw]:
    out = []
    for line in text.splitlines():
        if "=" not in line:
            continue
        left, right = [x.strip() for x in line.split("=", 1)]
        letters = normalize_letters(right)
        if letters:
            out.append(Draw(line.strip(), DrawType.ADDITION, list(letters), best=left,
                            solution_count=len(letters), solutions=right, indication=left))
    return out


def draws_to_text(draws: list[Draw]) -> str:
    lines = []
    for d in draws:
        if d.kind == DrawType.NUMBERS:
            lines.append(f"{' '.join(d.elements)} / {d.target}")
        else:
            lines.append("".join(d.elements))
    return "\n".join(lines)
