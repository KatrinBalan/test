import os
from datetime import datetime

import gspread
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Диаграмма Ганта Тест 2026", layout="wide")

GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/1DwXzHz6GP75TeY6FfjhrofBZBV14k5qzmR72bSNoGOs/edit?usp=sharing"
SHEET_NAME = "Гант Тест 2026"

# =========================================================
# ГЛОБАЛЬНЫЕ СТИЛИ DASHBOARD
# =========================================================
st.markdown("""
<style>

/* ===== ФОН ===== */
.stApp {
    background-color: #FAFAFA;
}

/* ===== ТЕНИ ===== */
.custom-table {
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

/* ===== ЗАГОЛОВКИ ===== */
h1, h2, h3 {
    color: #003138 !important;
}

/* ===== КАРТОЧКИ ===== */
.card {
    padding: 24px;
    border-radius: 18px;
    color: #111;
    font-size: 30px;
    font-weight: 600;
    box-shadow: 0 4px 14px rgba(0,0,0,0.08);
}

.card-number {
    font-size: 48px;
    font-weight: 800;
    margin-top: 10px;
}

.red { background: #ffd6d6; }
.yellow { background: #fff1b8; }
.green { background: #d8f5d0; }
.gray { background: #eeeeee; }

/* ===== ФИЛЬТРЫ ===== */
div[data-baseweb="select"] span[data-baseweb="tag"] {
    background-color: #00E755 !important;
    color: #003138 !important;
}

/* ===== ТАБЛИЦЫ STREAMLIT ===== */
table {
    width: 100%;
    border-collapse: collapse;
}

table td, table th {
    text-align: center !important;
    vertical-align: middle !important;
}

/* только для streamlit таблиц */
section[data-testid="stTable"] td:nth-child(2),
section[data-testid="stTable"] th:nth-child(2),
section[data-testid="stTable"] td:first-child,
section[data-testid="stTable"] th:first-child {
    text-align: left !important;
}

/* ===== ФИКС ДЛЯ STREAMLIT ===== */
section[data-testid="stTable"] td {
    text-align: center !important;
}

section[data-testid="stTable"] th {
    text-align: center !important;
}

section[data-testid="stTable"] td:first-child,
section[data-testid="stTable"] th:first-child {
    text-align: left !important;
}

/* ===== HTML-ТАБЛИЦЫ ===== */
.custom-table {
    width: 100%;
    border-collapse: collapse;
    background-color: #ffffff;
    border-radius: 12px;
    overflow: hidden;
}

.custom-table th {
    background-color: #eef3f7;
    color: #003138;
    text-align: center;
    padding: 10px;
    border: 1px solid #e0e0e0;
    font-weight: 600;
}

.custom-table td {
    background-color: #ffffff;
    padding: 10px;
    border: 1px solid #e0e0e0;
    vertical-align: middle;
    color: #1a1a1a;
}

/* ===== АНИМАЦИЯ ПРОГРЕСС-БАРА ===== */
.custom-table td div div {
    transition: width 0.6s ease;
}

/* ===== HOVER ДЛЯ СТРОК ТАБЛИЦ ===== */
.custom-table tbody tr:hover td {
    background-color: #f5f9fb !important;
}

/* ===== ЧИТАЕМОСТЬ ТАБЛИЦ ===== */
.custom-table td {
    font-size: 14px;
}

.custom-table th {
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# ФУНКЦИИ ЗАГРУЗКИ И ОБРАБОТКИ ДАННЫХ
# =========================================================
def read_google_sheet(sheet_url):
    if os.path.exists("nodal-kite-494604-f7-f62810bd5664.json"):
        gc = gspread.service_account(filename="nodal-kite-494604-f7-f62810bd5664.json")
    else:
        service_account_info = dict(st.secrets["gcp_service_account"])
        service_account_info["private_key"] = service_account_info["private_key"].replace("\\n", "\n")
        gc = gspread.service_account_from_dict(service_account_info)

    sh = gc.open_by_url(sheet_url)
    ws = sh.worksheet(SHEET_NAME)

    # ВАЖНО: UNFORMATTED_VALUE сохраняет числа как числа
    data = ws.get("A1:O", value_render_option="UNFORMATTED_VALUE")
    return pd.DataFrame(data)


def parse_date(value):
    if pd.isna(value) or str(value).strip() == "":
        return pd.NaT

    # Google Sheets date serial number
    if isinstance(value, (int, float)):
        return pd.to_datetime("1899-12-30") + pd.to_timedelta(value, unit="D")

    return pd.to_datetime(value, dayfirst=True, errors="coerce")


def parse_percent(value):
    if pd.isna(value) or str(value).strip() == "":
        return pd.NA

    value = str(value).replace("%", "").replace(",", ".").strip()

    try:
        number = float(value)
    except ValueError:
        return pd.NA

    return number / 100 if number > 1 else number


def is_number(value):
    try:
        float(value)
        return True
    except Exception:
        return False


def prepare_data(df):
    raw = df.copy().reset_index(drop=True)

    # На всякий случай расширяем таблицу до 15 колонок, если Google вернул меньше
    while raw.shape[1] < 15:
        raw[raw.shape[1]] = ""

    gantt = pd.DataFrame()

    # A = 0, B = 1, C = 2, H = 7, I = 8, L = 11, N = 13
    gantt["A"] = raw.iloc[:, 0]
    gantt["B"] = raw.iloc[:, 1]
    gantt["C_function"] = raw.iloc[:, 2]
    gantt["F_executor"] = raw.iloc[:, 5]
    gantt["H_deadline"] = raw.iloc[:, 7]
    gantt["I_fact"] = raw.iloc[:, 8]
    gantt["L_status"] = raw.iloc[:, 11]
    gantt["N_progress"] = raw.iloc[:, 13]

    gantt["row_number"] = gantt.index + 1

    gantt["A_text"] = gantt["A"].astype(str).str.strip()
    gantt["B_text"] = gantt["B"].astype(str).str.strip()
    gantt["function"] = gantt["C_function"].astype(str).str.strip()
    gantt["executor"] = gantt["F_executor"].astype(str).str.strip()
    gantt["executor"] = gantt["executor"].replace(["nan", "None", "<NA>", ""], "Без исполнителя")

    # Убираем служебные пустые значения
    for col in ["A_text", "B_text", "function"]:
        gantt[col] = gantt[col].replace(["nan", "None", "<NA>"], "")

    # Строки до 6-й строки не учитываем, как в формуле A6:A
    gantt = gantt[gantt["row_number"] >= 6].copy()

    # Этап = в A целое число: 0, 1, 2, 3...
    gantt["A_number"] = pd.to_numeric(
        gantt["A_text"].str.replace(",", ".", regex=False),
        errors="coerce"
    )

    gantt["is_stage"] = (
        gantt["A_number"].notna()
        & (gantt["A_number"] % 1 == 0)
        & (gantt["B_text"] != "")
    )

    # Задача = A не пустая и не число
    gantt["is_task"] = (
        (gantt["A_text"] != "")
        & ~gantt["is_stage"]
    )

    # ПРОСМОТР: протягиваем номер и название этапа вниз
    gantt["stage_num"] = pd.NA
    gantt["stage_name"] = pd.NA

    gantt.loc[gantt["is_stage"], "stage_num"] = gantt.loc[gantt["is_stage"], "A_number"].astype("Int64")
    gantt.loc[gantt["is_stage"], "stage_name"] = gantt.loc[gantt["is_stage"], "B_text"]

    gantt["stage_num"] = gantt["stage_num"].ffill()
    gantt["stage_name"] = gantt["stage_name"].ffill()

    gantt["task_name"] = gantt["B_text"]
    gantt["deadline"] = gantt["H_deadline"].apply(parse_date)
    gantt["fact_date"] = gantt["I_fact"].apply(parse_date)
    gantt["status"] = gantt["L_status"].astype(str).str.strip()
    gantt["progress"] = gantt["N_progress"].apply(parse_percent)

    return gantt


def calculate_kpi(gantt):
    now = pd.Timestamp.now(tz="Europe/Moscow").tz_localize(None)
    today = now.normalize()
    three_days = today + pd.Timedelta(days=3)

    tasks = gantt[gantt["is_task"]].copy()

    has_name = tasks["task_name"].astype(str).str.strip() != ""
    not_done = ~tasks["status"].str.lower().isin([
        "завершено",
        "заблокировано"
    ])

    overdue = tasks[
        has_name
        & not_done
        & tasks["deadline"].notna()
        & (tasks["deadline"] < today)
    ].shape[0]

    risk = tasks[
        has_name
        & not_done
        & tasks["deadline"].notna()
        & (tasks["deadline"] >= today)
        & (tasks["deadline"] <= three_days)
    ].shape[0]

    completed = tasks[
        has_name
        & (tasks["status"].str.lower() == "завершено")
    ].shape[0]

    progress_values = tasks["progress"].dropna()
    project_progress = progress_values.mean() if len(progress_values) else 0

    return overdue, risk, completed, project_progress


# =========================================================
# ФУНКЦИИ ОТРИСОВКИ HTML ТАБЛИЦ И ПРОГРЕСС-БАРОВ
# =========================================================
def color_progress(value):
    try:
        number = float(str(value).replace("%", "").replace(",", "."))
    except ValueError:
        return ""

    if number == 0:
        return "background-color: #eeeeee;"
    elif number < 25:
        return "background-color: #f4cccc;"
    elif number < 50:
        return "background-color: #f9cb9c;"
    elif number < 75:
        return "background-color: #fff2cc;"
    else:
        return "background-color: #b6d7a8;"


def color_overdue(value):
    if value > 0:
        return "background-color: #ffcccc;"
    return ""


def render_progress_bar(value):
    try:
        number = float(str(value).replace("%", "").replace(",", "."))
    except ValueError:
        return value

    # ширина бара
    width = number

    # цвет как у тебя
    if number == 0:
        color = "#eeeeee"
    elif number < 25:
        color = "#f4cccc"
    elif number < 50:
        color = "#f9cb9c"
    elif number < 75:
        color = "#fff2cc"
    else:
        color = "#b6d7a8"

    return f"""
    <div style="
        background:#f0f0f0;
        border-radius:6px;
        height:18px;
        position:relative;
    ">
        <div style="
            width:{width}%;
            background:{color};
            height:100%;
            border-radius:6px;
        "></div>
        <div style="
            position:absolute;
            width:100%;
            text-align:center;
            top:0;
            font-size:12px;
            line-height:18px;
        ">
            {number:.2f}%
        </div>
    </div>
    """


def render_html_table(df, left_columns):
    html = """
    <table class="custom-table">
        <thead><tr>
    """

    for col in df.columns:
        html += f"<th>{col}</th>"

    html += "</tr></thead><tbody>"

    for _, row in df.iterrows():
        html += "<tr>"
        for col in df.columns:
            value = row[col]
            align = "left" if col in left_columns else "center"

            # 👇 ВАЖНО: если это колонка прогресса — рисуем бар
            if col == "Прогресс, %":
                value = render_progress_bar(value)
                html += f'<td style="text-align:center;">{value}</td>'

            elif col in ["🔴Просрочено", "Просрочено"]:
                bg = "#ffd6d6" if int(value) > 0 else "#ffffff"
                html += f'<td style="text-align:center; background-color:{bg}; font-weight:600;">{value}</td>'

            elif col == "⚠️Риск (дедлайн ≤ 3 дня)":
                bg = "#fff1b8" if int(value) > 0 else "#ffffff"
                html += f'<td style="text-align:center; background-color:{bg}; font-weight:600;">{value}</td>'

            else:
                html += f'<td style="text-align:{align}; background-color:#ffffff;">{value}</td>'

        html += "</tr>"

    html += "</tbody></table>"
    return html


st.title("📊 Диаграмма Ганта Тест 2026")


# =========================================================
# СТИЛИ ФИЛЬТРОВ И НАВИГАЦИИ
# =========================================================
st.markdown("""
<style>

/* ===== ФИЛЬТРЫ (жёсткое переопределение) ===== */
div[data-baseweb="select"] span[data-baseweb="tag"] {
    background-color: #00E755 !important;
    color: #003138 !important;
    border: none !important;
}

/* текст внутри */
div[data-baseweb="select"] span[data-baseweb="tag"] span {
    color: #003138 !important;
}

/* крестик */
div[data-baseweb="select"] span[data-baseweb="tag"] svg {
    fill: #003138 !important;
}

/* hover */
div[data-baseweb="select"] span[data-baseweb="tag"]:hover {
    background-color: #00c94a !important;
}

/* ===== НАВИГАЦИЯ КНОПКАМИ ===== */

div[data-testid="stButton"] button,
.nav-active {
    width: 100% !important;
    height: 58px !important;
    min-height: 58px !important;
    padding: 0 18px !important;

    border-radius: 14px !important;
    box-sizing: border-box !important;

    display: flex !important;
    align-items: center !important;
    justify-content: center !important;

    font-size: 16px !important;
    font-weight: 700 !important;
    line-height: 1 !important;

    color: #003138 !important;
    box-shadow: none !important;
}

/* неактивная */
div[data-testid="stButton"] button {
    background-color: #f3f6f8 !important;
    border: 1px solid #dce5ea !important;
}

/* активная */
.nav-active {
    background-color: rgba(0, 231, 85, 0.18) !important;
    border: 1px solid rgba(0, 231, 85, 0.35) !important;
}

/* hover */
div[data-testid="stButton"] button:hover {
    background-color: #dfffe8 !important;
    border: 1px solid #00E755 !important;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# ЗАГРУЗКА И ПОДГОТОВКА ДАННЫХ ИЗ GOOGLE SHEETS
# =========================================================
try:
    full_df = read_google_sheet(GOOGLE_SHEET_URL)
    gantt = prepare_data(full_df)

    overdue, risk, completed, project_progress = calculate_kpi(gantt)

except Exception as e:
    st.error("Не удалось загрузить данные из Google Sheets.")
    st.code(str(e))
    st.stop()


# =========================================================
# НАВИГАЦИЯ МЕЖДУ СТРАНИЦАМИ DASHBOARD / PLAN VS FACT
# =========================================================
if "page" not in st.session_state:
    st.session_state.page = "🎛️ Дашборд"

nav_col1, nav_col2, info_col = st.columns([0.16, 0.16, 0.68])

with nav_col1:
    if st.session_state.page == "🎛️ Дашборд":
        st.markdown(
            '<div class="nav-active">🎛️ Дашборд</div>',
            unsafe_allow_html=True
        )
    else:
        if st.button("🎛️ Дашборд", use_container_width=True):
            st.session_state.page = "🎛️ Дашборд"
            st.rerun()

with nav_col2:
    if st.session_state.page == "📈 План VS Факт":
        st.markdown(
            '<div class="nav-active">📈 План VS Факт</div>',
            unsafe_allow_html=True
        )
    else:
        if st.button("📈 План VS Факт", use_container_width=True):
            st.session_state.page = "📈 План VS Факт"
            st.rerun()

with info_col:
    st.markdown(f"""
    <div style="
        display:flex;
        justify-content:flex-end;
    ">

    <div style="
        background:#ffffff;
        border-radius:18px;
        padding:16px 22px;
        box-shadow:0 4px 14px rgba(0,0,0,0.06);
        border:1px solid #edf1f4;
        margin-bottom:12px;
        margin-top:-10px;
        width:520px;
    ">

    <div style="
        font-size:20px;
        font-weight:700;
        color:#003138;
        margin-bottom:14px;
    ">
    ℹ️ Справочная информация
    </div>

    <div style="
        font-size:14px;
        line-height:1.35;
        color:#334;
    ">

    🕒 Все дедлайны рассчитываются по времени <b>МСК</b><br>

    ⚠️ <b>Риск</b> — дедлайн наступает в течение 3 дней<br>

    🔴 <b>Просрочено</b> — дедлайн истёк и задача не завершена<br>

    🔄 Данные обновляются автоматически из Google Sheets<br>

    📅 Последнее обновление: <b>{pd.Timestamp.now(tz='Europe/Moscow').strftime('%d.%m.%Y %H:%M:%S')}</b>

    </div>
    </div>
    """, unsafe_allow_html=True)

page = st.session_state.page


# =========================================================
# KPI КАРТОЧКИ ВЕРХНЕГО УРОВНЯ
# =========================================================
k1, k2, k3, k4 = st.columns(4)

# 1️⃣ Прогресс проекта
with k1:
    st.markdown(
        f'<div class="card gray">📈 Прогресс проекта<div class="card-number">{project_progress:.2%}</div></div>',
        unsafe_allow_html=True
    )

# 2️⃣ Просроченные
with k2:
    st.markdown(
        f'<div class="card red">🔴 Просроченные<div class="card-number">{overdue}</div></div>',
        unsafe_allow_html=True
    )

# 3️⃣ Риск
with k3:
    st.markdown(
        f'<div class="card yellow">⚠️ Риск 3 дня<div class="card-number">{risk}</div></div>',
        unsafe_allow_html=True
    )

# 4️⃣ Завершено
with k4:
    st.markdown(
        f'<div class="card green">✅ Завершено<div class="card-number">{completed}</div></div>',
        unsafe_allow_html=True
    )

st.divider()


# =========================================================
# БАЗОВЫЕ ДАННЫЕ ДЛЯ ФИЛЬТРОВ И ТАБЛИЦ
# =========================================================
tasks = gantt[gantt["is_task"]].copy()

tasks = tasks[
    tasks["task_name"].notna()
    & (tasks["task_name"].astype(str).str.strip() != "")
]

# Единая логика активных задач:
# завершенные и заблокированные задачи не считаются просрочкой и риском
inactive_statuses = ["завершено", "заблокировано"]

tasks["status_clean"] = (
    tasks["status"]
    .astype(str)
    .str.strip()
    .str.lower()
)

tasks["is_active_task"] = ~tasks["status_clean"].isin(inactive_statuses)

all_stages = sorted(
    tasks[
        tasks["stage_name"].notna()
        & (tasks["stage_name"].astype(str).str.strip() != "")
        & (~tasks["stage_name"].astype(str).str.lower().isin(["nan", "<na>", "none"]))
    ]["stage_name"].unique()
)


# =========================================================
# СТРАНИЦА: DASHBOARD
# =========================================================
if page == "🎛️ Дашборд":
    left_col, right_col = st.columns(2)

    with left_col:
        stages = sorted(tasks["stage_name"].dropna().unique())

        selected_stages = st.multiselect(
            "Фильтр по этапам",
            options=stages,
            default=stages
        )

        filtered_stage_tasks = tasks[tasks["stage_name"].isin(selected_stages)]

        # ===== БЛОК: СВОДНАЯ ПО ЭТАПАМ =====
        st.subheader("🚀 Сводная по этапам")

        stage_summary = (
            filtered_stage_tasks
            .groupby(["stage_num", "stage_name"], dropna=False)
            .agg({
                "task_name": "count",
                "progress": "mean"
            })
            .reset_index()
        )

        stage_summary["progress"] = stage_summary["progress"].fillna(0)
        stage_summary["Прогресс, %"] = (
            stage_summary["progress"] * 100
        ).map(lambda x: f"{x:.2f}%")

        if not stage_summary.empty:
            stage_table = stage_summary.rename(columns={
                "stage_num": "Номер этапа",
                "stage_name": "Название этапа",
                "task_name": "Кол-во задач"
            })[
                ["Номер этапа", "Название этапа", "Кол-во задач", "Прогресс, %"]
            ]

            st.markdown(
                render_html_table(stage_table, left_columns=["Название этапа"]),
                unsafe_allow_html=True
            )
        else:
            st.info("Нет данных по выбранным этапам.")

    with right_col:
        functions = sorted(tasks["function"].dropna().unique())

        selected_functions = st.multiselect(
            "Фильтр по функциям",
            options=functions,
            default=functions
        )

        filtered_function_tasks = tasks[tasks["function"].isin(selected_functions)]

        # ===== БЛОК: СВОДНАЯ ПО ФУНКЦИЯМ =====
        st.subheader("🧩 Сводная по функциям")

        now = pd.Timestamp.now(tz="Europe/Moscow").tz_localize(None)
        today = now.normalize()

        function_summary = (
            filtered_function_tasks
            .assign(
                overdue_flag=lambda df: (
                    (df["deadline"].notna())
                    & (df["deadline"] < today)
                    & (df["is_active_task"])
                ).astype(int)
            )
            .groupby("function", dropna=False)
            .agg({
                "task_name": "count",
                "progress": "mean",
                "overdue_flag": "sum"
            })
            .reset_index()
        )

        function_summary["progress"] = function_summary["progress"].fillna(0)
        function_summary["Прогресс, %"] = (
            function_summary["progress"] * 100
        ).map(lambda x: f"{x:.2f}%")

        if not function_summary.empty:
            function_table = function_summary.rename(columns={
                "function": "Функция",
                "task_name": "Кол-во задач",
                "overdue_flag": "Просрочено"
            })[
                ["Функция", "Кол-во задач", "Просрочено", "Прогресс, %"]
            ]

            st.markdown(
                render_html_table(function_table, left_columns=["Функция"]),
                unsafe_allow_html=True
            )
        else:
            st.info("Нет данных по выбранным функциям.")

    # =========================================================
    # НИЖНИЕ ТАБЛИЦЫ DASHBOARD
    # =========================================================
    st.markdown("<br>", unsafe_allow_html=True)

    people_col, problems_col = st.columns(2)

    now = pd.Timestamp.now(tz="Europe/Moscow").tz_localize(None)
    today = now.normalize()
    three_days = today + pd.Timedelta(days=3)

    # ===== БЛОК: ЗАГРУЗКА ЛЮДЕЙ =====
    with people_col:
        st.subheader("👥 Загрузка людей")

        people_tasks = tasks[
            tasks["deadline"].notna()
            & tasks["task_name"].notna()
            & (tasks["task_name"].astype(str).str.strip() != "")
        ].copy()

        people_tasks["in_work_flag"] = (
            people_tasks["status"].str.lower() == "выполняется"
        ).astype(int)

        people_tasks["overdue_flag"] = (
            (people_tasks["deadline"] < today)
            & (people_tasks["is_active_task"])
        ).astype(int)

        people_tasks["risk_flag"] = (
            (people_tasks["deadline"] >= today)
            & (people_tasks["deadline"] <= three_days)
            & (people_tasks["is_active_task"])
        ).astype(int)

        people_summary = (
            people_tasks
            .groupby("executor", dropna=False)
            .agg({
                "task_name": "count",
                "in_work_flag": "sum",
                "overdue_flag": "sum",
                "risk_flag": "sum"
            })
            .reset_index()
            .rename(columns={
                "executor": "Исполнитель",
                "task_name": "Всего задач",
                "in_work_flag": "⚙️В работе",
                "overdue_flag": "🔴Просрочено",
                "risk_flag": "⚠️Риск (дедлайн ≤ 3 дня)"
            })
        )

        st.markdown(
            render_html_table(people_summary, left_columns=["Исполнитель"]),
            unsafe_allow_html=True
        )

    # ===== БЛОК: ПРОБЛЕМНЫЕ ЗАДАЧИ =====
    with problems_col:
        st.subheader("🔴⚠️ Проблемные задачи")

        overdue_tasks = tasks[
            tasks["deadline"].notna()
            & tasks["task_name"].notna()
            & (tasks["task_name"].astype(str).str.strip() != "")
            & (tasks["deadline"] < today)
            & (tasks["is_active_task"])
        ].copy()

        risk_tasks = tasks[
            tasks["deadline"].notna()
            & tasks["task_name"].notna()
            & (tasks["task_name"].astype(str).str.strip() != "")
            & (tasks["deadline"] >= today)
            & (tasks["deadline"] <= three_days)
            & (tasks["is_active_task"])
        ].copy()

        overdue_list = overdue_tasks["task_name"].tolist()
        risk_list = risk_tasks["task_name"].tolist()
        risk_dates = risk_tasks["deadline"].dt.strftime("%d.%m.%Y").tolist()

        max_len = max(len(overdue_list), len(risk_list), len(risk_dates), 1)

        problem_table = pd.DataFrame({
            "🔴 Просроченные задачи": overdue_list + [""] * (max_len - len(overdue_list)),
            "⚠️ Риск (дедлайн ≤ 3 дня)": risk_list + [""] * (max_len - len(risk_list)),
            "⚠️ Дата окончания (по МСК)": risk_dates + [""] * (max_len - len(risk_dates)),
        })

        st.markdown(
            render_html_table(
                problem_table,
                left_columns=["🔴 Просроченные задачи", "⚠️ Риск (дедлайн ≤ 3 дня)"]
            ),
            unsafe_allow_html=True
        )


# =========================================================
# СТРАНИЦА: PLAN VS FACT
# =========================================================
if page == "📈 План VS Факт":
    left_col, right_col = st.columns(2)

    plan_fact_base = tasks[
        tasks["fact_date"].notna()
        & tasks["deadline"].notna()
        & tasks["task_name"].notna()
        & (tasks["task_name"].astype(str).str.strip() != "")
    ].copy()

    plan_fact_base["on_time_flag"] = (
        plan_fact_base["fact_date"] <= plan_fact_base["deadline"]
    ).astype(int)

    plan_fact_base["delay_flag"] = (
        plan_fact_base["fact_date"] > plan_fact_base["deadline"]
    ).astype(int)

    # ===== БЛОК: PLAN VS FACT ПО ЭТАПАМ =====
    with left_col:
        st.subheader("🚀 План VS Факт по этапам")

        selected_stages = st.multiselect(
            "Фильтр по этапам",
            options=all_stages,
            default=all_stages
        )

        filtered_stage_plan_fact = plan_fact_base[
            plan_fact_base["stage_name"].isin(selected_stages)
        ]

        stage_plan_fact_summary = (
            filtered_stage_plan_fact
            .groupby(["stage_num", "stage_name"], dropna=False)
            .agg({
                "on_time_flag": "sum",
                "delay_flag": "sum"
            })
            .reset_index()
            .rename(columns={
                "stage_num": "Этап",
                "stage_name": "Название",
                "on_time_flag": "В срок",
                "delay_flag": "С задержкой"
            })
        )

        if not stage_plan_fact_summary.empty:
            st.markdown(
                render_html_table(
                    stage_plan_fact_summary,
                    left_columns=["Название"]
                ),
                unsafe_allow_html=True
            )
        else:
            st.info("Нет данных по План VS Факт по этапам.")

    # ===== БЛОК: PLAN VS FACT ПО ФУНКЦИЯМ =====
    with right_col:
        st.subheader("🧩 План VS Факт по функциям")

        functions = sorted(plan_fact_base["function"].dropna().unique())

        selected_functions = st.multiselect(
            "Фильтр по функциям",
            options=functions,
            default=functions
        )

        filtered_function_plan_fact = plan_fact_base[
            plan_fact_base["function"].isin(selected_functions)
        ]

        function_plan_fact_summary = (
            filtered_function_plan_fact
            .groupby("function", dropna=False)
            .agg({
                "on_time_flag": "sum",
                "delay_flag": "sum"
            })
            .reset_index()
            .rename(columns={
                "function": "Функция",
                "on_time_flag": "В срок",
                "delay_flag": "С задержкой"
            })
        )

        if not function_plan_fact_summary.empty:
            st.markdown(
                render_html_table(
                    function_plan_fact_summary,
                    left_columns=["Функция"]
                ),
                unsafe_allow_html=True
            )
        else:
            st.info("Нет данных по План VS Факт по функциям.")

    # ===== БЛОК: PLAN VS FACT ПО ИСПОЛНИТЕЛЯМ =====
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("👥 План VS Факт по исполнителям")

    people_plan_fact_summary = (
        plan_fact_base
        .groupby("executor", dropna=False)
        .agg({
            "on_time_flag": "sum",
            "delay_flag": "sum"
        })
        .reset_index()
        .rename(columns={
            "executor": "Исполнитель",
            "on_time_flag": "В срок",
            "delay_flag": "С задержкой"
        })
    )

    if not people_plan_fact_summary.empty:
        st.markdown(
            render_html_table(
                people_plan_fact_summary,
                left_columns=["Исполнитель"]
            ),
            unsafe_allow_html=True
        )
    else:
        st.info("Нет данных по План VS Факт по исполнителям.")


# =========================================================
# FOOTER
# =========================================================
st.caption("Источник: Google Sheets")

st.caption(
    f"Последнее обновление: {pd.Timestamp.now(tz='Europe/Moscow').strftime('%d.%m.%Y %H:%M:%S')}"
)