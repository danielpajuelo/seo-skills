from collections import Counter
from inputs import cohort, read, require, stamp, validate_plan
from metrics import aggregate, estimate


def build(folder):
    require(not folder.is_symlink(), "Directorio no admitido")
    cfg = read(folder / "experiment.json")
    thresholds = cfg.get("thresholds", {})
    require(
        isinstance(thresholds, dict) and all(type(n) == int and 1 <= n <= 50000 for n in thresholds.values()),
        "Umbral inválido",
    )
    mode = cfg["mode"]
    require(mode in ("draft", "paired", "groups", "pilot", "history"), "Modo desconocido")
    name = cfg["name"]
    require(isinstance(name, str) and 0 < len(name) <= 150, "Nombre de experimento inválido")
    w = cfg.get("watcher") or {}
    if w or mode == "draft":
        validate_plan(w)
    if mode == "draft":
        return dict(
            name=name,
            synthetic=cfg.get("synthetic") is True,
            mode=mode,
            phase="Borrador",
            pending=w.get("pending", []),
            method=w.get("method"),
            duration=w.get("days"),
            target=w.get("effect_pct"),
        )
    start, end, first, asof, final = [stamp(cfg[k]) for k in ("start", "end", "baseline", "as_of", "final_through")]
    launch = stamp(cfg.get("launch") or cfg["start"])
    require(
        first < launch <= start <= end and final <= asof and final >= first and (end - first).days <= 730,
        "Revisa los periodos y el corte definitivo",
    )
    target = cfg.get("target")
    require(target is None or type(target) in (float, int) and 0 < target <= 100, "Objetivo inválido")
    units, groups = cohort(folder, cfg, mode, launch, asof, end)
    dates, split, days, pre, post, missing, series, impressions = aggregate(
        folder, units, groups, first, launch, start, end, final)
    total = (end - start).days + 1
    phase = (
        "Histórico"
        if mode == "history"
        else "Pendiente"
        if asof < start
        else "En curso"
        if asof < end
        else "Esperando datos"
        if final < end
        else "Cerrado"
    )
    issues = Counter(reason for r in units.values() for reason in r["issues"])
    blockers = []
    if mode != "paired" or cfg.get("method") != "paired_did":
        blockers.append("Diseño descriptivo o método sin estimador compatible.")
    if phase != "Cerrado":
        blockers.append("No se ha completado el periodo de evaluación.")
    if issues:
        blockers.append("Hay huecos o incidencias pendientes.")
    if w and (
        w.get("delay_days") != (start - launch).days
        or cfg.get("plan_checked") is not True
        or w.get("method") != cfg.get("method")
        or w.get("days") != total
        or w.get("effect_pct") != target
        or series[0]["count"] > w["max_treated_pages"]
    ):
        blockers.append("El reparto o los parámetros difieren de la planificación.")
    if not all(
        cfg.get(k) is True for k in ("approved", "randomized", "verified", "independent", "fixed_end", "aa_checked")
    ):
        blockers.append("Falta validar el protocolo, las fuentes o la asignación.")
    if not cfg.get("owner") or not cfg.get("rollback") or not cfg.get("harm_thresholds"):
        blockers.append("Falta responsable, regla de daño o plan de reversión.")
    if not cfg.get("frozen_on") or stamp(cfg["frozen_on"]) >= launch:
        blockers.append("Sin registro del diseño anterior al despliegue.")
    harm = cfg.get("harm_thresholds")
    require(harm is None or isinstance(harm, str), "La regla de daño debe ser texto")
    if cfg.get("harm_reviewed_through") != str(end) or final < end:
        blockers.append("Revisión manual de daño pendiente al cierre.")
    result = None
    if not blockers:
        result = estimate(units, pre, post, days)
        if not result:
            blockers.append("Se requieren 30 parejas como mínimo, referencia positiva y variación.")
    events = cfg.get("events", [])
    require(
        isinstance(events, list)
        and all(isinstance(e, list) and len(e) == 2 and isinstance(e[1], str) and stamp(e[0]) <= asof for e in events),
        "Revisa los eventos",
    )
    return dict(
        name=name,
        harm=harm,
        harm_checked=cfg.get("harm_reviewed_through") == str(end) and final >= end,
        synthetic=cfg.get("synthetic") is True,
        thresholds=thresholds,
        mode=mode,
        phase=phase,
        method=cfg.get("method", mode),
        start=str(start),
        launch=str(launch),
        end=str(end),
        first=str(first),
        asof=str(asof),
        final=str(final),
        target=target,
        total=total,
        elapsed=max(0, min(total, (asof - start).days + 1)),
        dates=list(map(str, dates)),
        split=split,
        days=days,
        series=series,
        impressions=impressions,
        pages=list(units.values()),
        issues=issues,
        missing=missing,
        expected=len(units) * len(dates),
        events=sorted(events, reverse=True),
        result=result,
        blockers=blockers,
    )
