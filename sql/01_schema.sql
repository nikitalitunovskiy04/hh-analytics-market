-- ============================================================================
-- sql/01_schema.sql — DDL для пайплайна мониторинга вакансий аналитика (RU + BY)
-- ============================================================================
-- Назначение: создание всех схем (raw, clean, mart, etl), таблиц, индексов и
--             начального наполнения справочника навыков (raw.skill_dictionary).
-- Порядок применения: выполнять один раз при развёртывании БД. Скрипт
--             идемпотентен (IF NOT EXISTS / ON CONFLICT DO NOTHING), повторный
--             прогон не вызывает ошибок и не дублирует данные.
-- ============================================================================

-- 0. Схемы ---------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS clean;
CREATE SCHEMA IF NOT EXISTS mart;
CREATE SCHEMA IF NOT EXISTS etl;

-- 1. Слой raw ------------------------------------------------------------

CREATE TABLE IF NOT EXISTS raw.vacancies (
    vacancy_id        TEXT NOT NULL,
    snapshot_date     DATE NOT NULL,
    area_id           INT,
    area_name         TEXT,
    country_code      TEXT,
    published_at      TIMESTAMPTZ,
    name              TEXT,
    employer_id       TEXT,
    employer_name     TEXT,
    experience_id     TEXT,
    schedule_id       TEXT,
    employment_id     TEXT,
    salary_from       NUMERIC,
    salary_to         NUMERIC,
    salary_currency   TEXT,
    salary_gross      BOOLEAN,
    key_skills        JSONB,
    description       TEXT,
    alternate_url     TEXT,
    raw_payload       JSONB,
    loaded_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (vacancy_id, snapshot_date)
);

COMMENT ON TABLE raw.vacancies IS 'Сырой снимок вакансии из API hh.ru на дату snapshot_date. Хранится как есть, без нормализации.';

CREATE TABLE IF NOT EXISTS raw.skill_dictionary (
    raw_name         TEXT PRIMARY KEY,
    canonical_name   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_skill_dictionary_canonical
    ON raw.skill_dictionary (canonical_name);

COMMENT ON TABLE raw.skill_dictionary IS 'Словарь синонимов навыков: raw_name (как встречается в тексте) -> canonical_name (каноничное название для витрин). Список расширяется по мере появления новых навыков в данных.';


-- 2. Слой clean ----------------------------------------------------------

CREATE TABLE IF NOT EXISTS clean.vacancies (
    vacancy_id           TEXT NOT NULL,
    snapshot_date        DATE NOT NULL,
    country_code         TEXT NOT NULL CHECK (country_code IN ('RU', 'BY')),
    area_name            TEXT,
    city                 TEXT,
    published_at         TIMESTAMPTZ,
    name                 TEXT,
    employer_name        TEXT,
    experience_level     TEXT CHECK (experience_level IN ('no_experience', 'junior', 'middle', 'senior')),
    schedule             TEXT CHECK (schedule IN ('office', 'remote', 'hybrid', 'flexible')),
    is_remote            BOOLEAN NOT NULL DEFAULT FALSE,
    is_analyst_role      BOOLEAN NOT NULL DEFAULT FALSE,
    salary_from          NUMERIC,
    salary_to            NUMERIC,
    salary_currency      TEXT,
    salary_mid_original  NUMERIC,
    salary_mid_rub       NUMERIC,
    salary_mid_byn       NUMERIC,
    key_skills_raw       JSONB,
    loaded_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (vacancy_id, snapshot_date)
);

COMMENT ON TABLE clean.vacancies IS 'Очищенные и нормализованные вакансии. Одна строка на vacancy_id + snapshot_date.';

CREATE INDEX IF NOT EXISTS idx_clean_vacancies_country
    ON clean.vacancies (country_code);

CREATE INDEX IF NOT EXISTS idx_clean_vacancies_experience
    ON clean.vacancies (experience_level);

CREATE TABLE IF NOT EXISTS clean.vacancy_skills (
    vacancy_id        TEXT NOT NULL,
    snapshot_date     DATE NOT NULL,
    skill_canonical   TEXT NOT NULL,
    PRIMARY KEY (vacancy_id, snapshot_date, skill_canonical)
);

COMMENT ON TABLE clean.vacancy_skills IS 'Связь вакансия — навык (many-to-many). skill_canonical берётся из raw.skill_dictionary.';

CREATE INDEX IF NOT EXISTS idx_vacancy_skills_canonical
    ON clean.vacancy_skills (skill_canonical);
CREATE TABLE IF NOT EXISTS raw.fx_rates (
    rate_date   DATE NOT NULL,
    pair        TEXT NOT NULL,
    rate        NUMERIC NOT NULL,
    source      TEXT,
    PRIMARY KEY (rate_date, pair)
);

COMMENT ON TABLE raw.fx_rates IS 'Курсы валют для будущих сравнений RUB/BYN. В MVP не заполняется.';


-- 3. Слой mart -----------------------------------------------------------

CREATE TABLE IF NOT EXISTS mart.vacancy_daily_snapshot (
    vacancy_id         TEXT NOT NULL,
    snapshot_date      DATE NOT NULL,
    country_code       TEXT NOT NULL CHECK (country_code IN ('RU', 'BY')),
    area_name          TEXT,
    city               TEXT,
    name               TEXT,
    employer_name      TEXT,
    experience_level   TEXT,
    schedule           TEXT,
    is_remote          BOOLEAN NOT NULL DEFAULT FALSE,
    salary_from        NUMERIC,
    salary_to          NUMERIC,
    salary_currency    TEXT,
    salary_mid_rub     NUMERIC,
    salary_mid_byn     NUMERIC,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (vacancy_id, snapshot_date)
);

COMMENT ON TABLE mart.vacancy_daily_snapshot IS 'Ежедневный снимок вакансий для витрины аналитики.';

CREATE TABLE IF NOT EXISTS mart.skills_freq (
    skill_canonical    TEXT NOT NULL,
    country_code       TEXT NOT NULL CHECK (country_code IN ('RU', 'BY')),
    experience_level   TEXT,
    snapshot_week      DATE NOT NULL,
    vacancies_cnt      INT NOT NULL DEFAULT 0,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (skill_canonical, country_code, experience_level, snapshot_week)
);

COMMENT ON TABLE mart.skills_freq IS 'Частота встречи навыка по неделям, странам и уровням опыта.';

CREATE TABLE IF NOT EXISTS mart.salary_by_exp_city (
    country_code       TEXT NOT NULL CHECK (country_code IN ('RU', 'BY')),
    city               TEXT NOT NULL,
    experience_level   TEXT NOT NULL,
    salary_currency    TEXT NOT NULL,
    snapshot_week      DATE NOT NULL,
    vacancies_cnt      INT NOT NULL DEFAULT 0,
    salary_min         NUMERIC,
    salary_p25         NUMERIC,
    salary_median      NUMERIC,
    salary_p75         NUMERIC,
    salary_max         NUMERIC,
    salary_avg         NUMERIC,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (country_code, city, experience_level, salary_currency, snapshot_week)
);

COMMENT ON TABLE mart.salary_by_exp_city IS 'Перцентили и средняя зарплата по городу, опыту и валюте.';

CREATE TABLE IF NOT EXISTS mart.remote_share (
    country_code       TEXT NOT NULL CHECK (country_code IN ('RU', 'BY')),
    city               TEXT NOT NULL,
    snapshot_week      DATE NOT NULL,
    total_vacancies    INT NOT NULL DEFAULT 0,
    remote_vacancies   INT NOT NULL DEFAULT 0,
    remote_share       NUMERIC(5, 4),
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (country_code, city, snapshot_week)
);

COMMENT ON TABLE mart.remote_share IS 'Доля удалённых вакансий по городу и неделе.';

CREATE TABLE IF NOT EXISTS mart.lifecycle (
    vacancy_id     TEXT NOT NULL PRIMARY KEY,
    first_seen     DATE,
    last_seen      DATE,
    days_alive     INT,
    country_code   TEXT CHECK (country_code IN ('RU', 'BY')),
    status         TEXT CHECK (status IN ('active', 'closed', 'archived')),
    loaded_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE mart.lifecycle IS 'Время жизни вакансии на сайте (от первого до последнего снимка).';

CREATE TABLE IF NOT EXISTS mart.weekly_dynamics (
    country_code   TEXT NOT NULL CHECK (country_code IN ('RU', 'BY')),
    week_start     DATE NOT NULL,
    vacancies_cnt  INT NOT NULL DEFAULT 0,
    avg_salary_rub NUMERIC,
    avg_salary_byn NUMERIC,
    remote_cnt     INT NOT NULL DEFAULT 0,
    loaded_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (country_code, week_start)
);

COMMENT ON TABLE mart.weekly_dynamics IS 'Динамика количества вакансий и зарплат по неделям и странам.';

CREATE INDEX IF NOT EXISTS idx_weekly_dynamics_country_week
    ON mart.weekly_dynamics (country_code, week_start);

-- 4. Слой etl ------------------------------------------------------------

CREATE TABLE IF NOT EXISTS etl.run_log (
    run_id          BIGSERIAL PRIMARY KEY,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ,
    status          TEXT NOT NULL CHECK (status IN ('running', 'success', 'failed')),
    mode            TEXT,
    date_from       DATE,
    date_to         DATE,
    rows_extracted  INT,
    rows_loaded     INT,
    error           TEXT
);

COMMENT ON TABLE etl.run_log IS 'Лог запусков ETL-пайплайна (статус, режимы full/incremental, ошибки).';

-- 5. Начальное наполнение справочника навыков ----------------------------

INSERT INTO raw.skill_dictionary (raw_name, canonical_name) VALUES
-- SQL
('sql', 'SQL'),
('s q l', 'SQL'),
('postgresql', 'PostgreSQL'),
('postgres', 'PostgreSQL'),
('ms sql', 'MS SQL Server'),
('mssql', 'MS SQL Server'),
('mysql', 'MySQL'),
('pl/sql', 'PL/SQL'),
('plsql', 'PL/SQL'),
-- Python
('python', 'Python'),
('py', 'Python'),
('pandas', 'Pandas'),
('numpy', 'NumPy'),
-- Excel / таблицы
('excel', 'Excel'),
('ms excel', 'Excel'),
('google sheets', 'Google Sheets'),
-- Power BI
('power bi', 'Power BI'),
('powerbi', 'Power BI'),
('pbi', 'Power BI'),
('dax', 'DAX'),
-- BI / визуализация
('tableau', 'Tableau'),
('superset', 'Apache Superset'),
('apache superset', 'Apache Superset'),
('metabase', 'Metabase'),
('looker', 'Looker'),
('qlik', 'Qlik'),
('qlikview', 'QlikView'),
('qlik sense', 'Qlik Sense'),
('power query', 'Power Query'),
-- Инструменты данных
('airflow', 'Apache Airflow'),
('apache airflow', 'Apache Airflow'),
('dbt', 'dbt'),
('data build tool', 'dbt'),
('docker', 'Docker'),
('git', 'Git'),
('clickhouse', 'ClickHouse'),
('vertica', 'Vertica'),
('greenplum', 'Greenplum'),
-- Аналитика и метрики
('a/b', 'A/B-тестирование'),
('ab', 'A/B-тестирование'),
('a/b testing', 'A/B-тестирование'),
('split testing', 'A/B-тестирование'),
('статистика', 'Статистика'),
('product metrics', 'Product Metrics'),
('продуктовые метрики', 'Product Metrics'),
('юнит-экономика', 'Product Metrics')
ON CONFLICT (raw_name) DO NOTHING;