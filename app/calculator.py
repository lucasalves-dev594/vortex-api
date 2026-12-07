"""Lógica pura (sem banco) da calculadora de suplementação e dos lembretes."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DISCLAIMER = (
    "Referência geral para adultos saudáveis, não substitui orientação de médico ou "
    "nutricionista. Gestantes, pessoas com doenças (ex.: renais, cardíacas) ou que usam "
    "medicamentos devem consultar um profissional antes de usar."
)


@dataclass(frozen=True)
class Reference:
    label: str
    unit: str
    period: str  # "day" ou "dose"
    notes: tuple[str, ...]


REFERENCES: dict[str, Reference] = {
    "creatine": Reference(
        "Creatina monohidratada",
        "g",
        "day",
        (
            "3 a 5 g por dia é a faixa de manutenção mais estudada.",
            "Fase de saturação (carga) não é necessária; o efeito vem com o uso contínuo.",
            "Tome todo dia, inclusive nos dias sem treino.",
        ),
    ),
    "caffeine": Reference(
        "Cafeína",
        "mg",
        "dose",
        (
            "Referência: até 3 mg por kg de peso em uma única dose, limitado a 400 mg por dia.",
            "Conte todas as fontes: café, chás, energéticos e pré-treinos.",
            "Evite nas horas que antecedem o sono.",
        ),
    ),
    "protein": Reference(
        "Proteína total (dieta + suplemento)",
        "g",
        "day",
        (
            "1,4 a 2,0 g por kg de peso por dia é a faixa usual para quem treina.",
            "É o total do dia: comida conta. O suplemento serve para completar o que falta.",
        ),
    ),
}

CAFFEINE_MG_PER_KG = 3.0
CAFFEINE_DAILY_LIMIT_MG = 400.0
PROTEIN_G_PER_KG = (1.4, 2.0)
CREATINE_G_PER_DAY = (3.0, 5.0)


def dose_for(key: str, weight_kg: float, diet_protein_g: float | None = None) -> dict:
    """Devolve a referência de dose para o suplemento. Levanta KeyError se desconhecido."""
    ref = REFERENCES[key]
    notes = list(ref.notes)
    dose_min = dose_max = daily_limit = None

    if key == "creatine":
        dose_min, dose_max = CREATINE_G_PER_DAY
    elif key == "caffeine":
        dose_max = round(min(CAFFEINE_MG_PER_KG * weight_kg, CAFFEINE_DAILY_LIMIT_MG), 0)
        daily_limit = CAFFEINE_DAILY_LIMIT_MG
    elif key == "protein":
        dose_min = round(PROTEIN_G_PER_KG[0] * weight_kg, 0)
        dose_max = round(PROTEIN_G_PER_KG[1] * weight_kg, 0)
        if diet_protein_g is not None:
            gap_min = max(0.0, dose_min - diet_protein_g)
            gap_max = max(0.0, dose_max - diet_protein_g)
            notes.append(
                f"Com {diet_protein_g:g} g vindos da dieta, faltam de {gap_min:g} a {gap_max:g} g por dia."
            )

    return {
        "supplement": key,
        "label": ref.label,
        "weight_kg": weight_kg,
        "unit": ref.unit,
        "period": ref.period,
        "dose_min": dose_min,
        "dose_max": dose_max,
        "daily_limit": daily_limit,
        "notes": notes,
        "disclaimer": DISCLAIMER,
    }


def stock_summary(
    servings_remaining: float,
    daily_servings: float,
    container_servings: float,
    price_brl: float | None,
    today: date,
    lead_days: int = 7,
) -> dict:
    days = servings_remaining / daily_servings
    runs_out_on = today + timedelta(days=int(days))
    cost_per_serving = price_brl / container_servings if price_brl is not None else None
    cost_per_day = cost_per_serving * daily_servings if cost_per_serving is not None else None
    return {
        "servings_remaining": servings_remaining,
        "days_remaining": round(days, 1),
        "runs_out_on": runs_out_on,
        "reorder_by": runs_out_on - timedelta(days=lead_days),
        "low_stock": days <= lead_days,
        "cost_per_serving": None if cost_per_serving is None else round(cost_per_serving, 2),
        "cost_per_day": None if cost_per_day is None else round(cost_per_day, 2),
        "cost_per_30_days": None if cost_per_day is None else round(cost_per_day * 30, 2),
    }


def upcoming_occurrences(reminders, tz: ZoneInfo, now: datetime, hours: int = 24):
    """Próximos horários (no fuso do usuário) dos lembretes ativos dentro da janela.

    `reminders` precisa ter .active, .time_of_day ("HH:MM") e .days_of_week (0=segunda).
    Retorna lista de (datetime_local, reminder) ordenada por horário.
    """
    now_local = now.astimezone(tz)
    end = now_local + timedelta(hours=hours)
    found = []
    for r in reminders:
        if not r.active:
            continue
        hh, mm = (int(p) for p in r.time_of_day.split(":"))
        for offset in range(0, hours // 24 + 2):
            day = (now_local + timedelta(days=offset)).date()
            if day.weekday() not in r.days_of_week:
                continue
            occ = datetime.combine(day, time(hh, mm), tzinfo=tz)
            if now_local <= occ <= end:
                found.append((occ, r))
    found.sort(key=lambda item: item[0])
    return found
