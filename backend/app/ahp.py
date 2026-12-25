"""
Метод анализа иерархий (AHP) Т. Саати.

Шаг 1  build_matrix()          — матрица попарных сравнений критериев
Шаг 2  consistency()           — проверка согласованности критериев (CI, CR)
Шаг 3  priority_vector()       — вектор приоритетов критериев w
Шаг 4  alternatives_matrix()   — матрицы попарных сравнений альтернатив
Шаг 5  consistency()           — проверка согласованности альтернатив
Шаг 6  priority_vector()       — локальные приоритеты, матрица S
Шаг 7  solve()                 — синтез v = S·w и ранжирование (итоговый подбор)
"""
from __future__ import annotations

import numpy as np

# Фундаментальная шкала отношений Саати (табл. 5.2)
SAATY_SCALE = (1/9, 1/8, 1/7, 1/6, 1/5, 1/4, 1/3, 1/2,
               1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0)

_LOG_SCALE = np.log(np.array(SAATY_SCALE))

# Случайные индексы согласованности Саати (табл. 5.3), n = 1..10
RI = {1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
      6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}

_RI_CACHE: dict[int, float] = {}

PRIORITY_METHODS = ("eigenvector", "column_sum", "geometric_mean")
CR_LIMIT = 0.1


def random_index(n: int, trials: int = 400) -> float:
    """RI(n) — средний CI случайно заполненных матриц порядка n.
    Для n <= 10 берётся таблица Саати. Для n > 10 таблица не определена,
    поэтому RI оценивается методом Монте-Карло: генерируются случайные
    взаимно обратные матрицы по шкале 1-9 и усредняется их CI.
    """
    if n <= 2:
        return 0.0
    if n in RI:
        return RI[n]
    if n not in _RI_CACHE:
        rng = np.random.default_rng(20260101 + n)
        scale = np.array(SAATY_SCALE)
        rows, cols = np.triu_indices(n, 1)
        matrices = np.ones((trials, n, n), dtype=float)
        values = scale[rng.integers(0, scale.size, size=(trials, rows.size))]
        matrices[:, rows, cols] = values
        matrices[:, cols, rows] = 1.0 / values
        lambda_max = np.linalg.eigvals(matrices).real.max(axis=1)
        _RI_CACHE[n] = float(np.mean((lambda_max - n) / (n - 1)))
    return _RI_CACHE[n]


def _is_saaty(value: float) -> bool:
    return any(abs(value - s) < 1e-9 for s in SAATY_SCALE)


# ---------------- ШАГ 1 ----------------
def build_matrix(comparisons, size: int) -> np.ndarray:
    """Взаимно обратная матрица попарных сравнений критериев n x n.
    Пользователь задаёт верхний треугольник (n(n-1)/2 сравнений),
    нижний восстанавливается как a_ji = 1 / a_ij, на диагонали единицы.
    """
    matrix = np.ones((size, size), dtype=float)
    for item in comparisons:
        i, j, value = int(item["i"]), int(item["j"]), float(item["value"])
        if not (0 <= i < j < size):
            raise ValueError("Некорректная пара критериев")
        if not _is_saaty(value):
            raise ValueError("Используйте шкалу Саати от 1/9 до 9")
        matrix[i, j] = value
        matrix[j, i] = 1.0 / value
    return matrix


# ---------------- ШАГИ 2 и 5 ----------------
def consistency(matrix: np.ndarray):
    """lambda_max, CI = (lambda_max - n)/(n - 1), CR = CI / RI(n).
    Матрица считается согласованной при CR <= 0.1.
    Для n <= 2 любая взаимно обратная матрица согласована по построению.
    """
    n = matrix.shape[0]
    lambda_max = float(np.max(np.linalg.eigvals(matrix).real))
    if n <= 2:
        return lambda_max, 0.0, 0.0
    ci = max(0.0, (lambda_max - n) / (n - 1))
    cr = ci / random_index(n)
    return lambda_max, float(ci), float(cr)


# ---------------- ШАГИ 3 и 6 ----------------
def priority_vector(matrix: np.ndarray, method: str = "eigenvector") -> np.ndarray:
    """Вектор приоритетов, нормированный к сумме 1. Три метода."""
    n = matrix.shape[0]
    if method == "eigenvector":
        # метод главного собственного вектора: A w = lambda_max w
        # (по теореме Перрона-Фробениуса вектор единственный и положительный)
        values, vectors = np.linalg.eig(matrix)
        k = int(np.argmax(values.real))
        w = np.abs(vectors[:, k].real)
    elif method == "column_sum":
        # нормализация столбцов и усреднение строк (листинг AHP.py, функция norm)
        w = (matrix / matrix.sum(axis=0)).sum(axis=1) / n
    elif method == "geometric_mean":
        # среднее геометрическое строк (Crawford & Williams)
        w = np.power(np.prod(matrix, axis=1), 1.0 / n)
    else:
        raise ValueError(f"Неизвестный метод расчёта приоритетов: {method}")
    total = float(w.sum())
    if total <= 0:
        raise ValueError("Не удалось вычислить вектор приоритетов")
    return w / total


def _saaty_ratio(a: float, b: float) -> float:
    """Отношение оценок, округлённое до ближайшего значения шкалы Саати.
    Логарифмическая метрика сохраняет взаимную обратность:
    округление(x) и округление(1/x) дают взаимно обратные значения.
    """
    k = int(np.argmin(np.abs(_LOG_SCALE - np.log(a / b))))
    return SAATY_SCALE[k]


# ---------------- ШАГ 4 ----------------
def alternatives_matrix(products, criterion: int) -> np.ndarray:
    """Матрица попарных сравнений альтернатив m x m по одному критерию.
    Экспертные оценки альтернатив r_ij (шкала 1..9) переводятся в сравнения
    a_ik = r_ij / r_kj с округлением до фундаментальной шкалы Саати.
    """
    ratings = [max(1.0, min(9.0, float(p["scores"][criterion]))) for p in products]
    m = len(ratings)
    matrix = np.ones((m, m), dtype=float)
    for i in range(m):
        for k in range(i + 1, m):
            value = _saaty_ratio(ratings[i], ratings[k])
            matrix[i, k] = value
            matrix[k, i] = 1.0 / value
    return matrix


# ---------------- ШАГИ 1-7 ----------------
def solve(products, comparisons, criteria_names, method: str = "eigenvector") -> dict:
    """Полный цикл AHP.
    products       — список допустимых альтернатив (конфигураций ПК)
    comparisons    — попарные сравнения критериев [{"i","j","value"}, ...]
    criteria_names — названия критериев (задают порядок столбцов матрицы S)
    method         — способ расчёта приоритетов (шаги 3 и 6)
    Возвращает веса критериев w, матрицу локальных приоритетов S,
    глобальные приоритеты v = S·w, ранги и показатели согласованности.
    """
    if method not in PRIORITY_METHODS:
        raise ValueError(f"Метод должен быть одним из: {', '.join(PRIORITY_METHODS)}")
    if len(products) < 2:
        raise ValueError("Для попарного сравнения нужно не менее двух альтернатив")

    n, m = len(criteria_names), len(products)

    A = build_matrix(comparisons, n)                       # шаг 1
    lam, ci, cr = consistency(A)                           # шаг 2
    w = priority_vector(A, method)                         # шаг 3

    S = np.zeros((m, n), dtype=float)
    local_checks, local_matrices = [], []
    for j in range(n):
        B = alternatives_matrix(products, j)               # шаг 4
        b_lam, b_ci, b_cr = consistency(B)                 # шаг 5
        S[:, j] = priority_vector(B, method)               # шаг 6
        local_checks.append({
            "criterion": criteria_names[j],
            "lambda_max": b_lam, "ci": b_ci, "cr": b_cr,
            "ri": random_index(m),
            "acceptable": b_cr <= CR_LIMIT,
        })
        local_matrices.append(B.tolist())

    # ШАГ 7 — итоговый подбор: аддитивный синтез и ранжирование
    v = S @ w
    order = np.argsort(-v, kind="stable")
    ranks = np.empty(m, dtype=int)
    ranks[order] = np.arange(1, m + 1)

    return {
        "method": method,
        "criteria_weights": w.tolist(),
        "criteria_matrix": A.tolist(),
        "criteria_consistency": {
            "lambda_max": lam, "ci": ci, "cr": cr,
            "ri": random_index(n), "acceptable": cr <= CR_LIMIT,
        },
        "score_matrix": S.tolist(),
        "alternatives_consistency": local_checks,
        "alternatives_matrices": local_matrices,
        "global_priorities": v.tolist(),
        "ranks": ranks.tolist(),
        "best_index": int(order[0]),
    }