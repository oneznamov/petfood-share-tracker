IF SCHEMA_ID('stg') IS NULL EXEC('CREATE SCHEMA stg');
IF SCHEMA_ID('map') IS NULL EXEC('CREATE SCHEMA map');
IF SCHEMA_ID('trk') IS NULL EXEC('CREATE SCHEMA trk');
GO
-- Same column order as the file. Text only, so bad values reach the checks.
IF OBJECT_ID('stg.sales') IS NULL
CREATE TABLE stg.sales (
    week_start varchar(20) NULL,
    store_code varchar(20) NULL,
    item_code  varchar(20) NULL,
    units      varchar(30) NULL,
    value      varchar(30) NULL
);
-- supplier and category stay NULL until somebody maps a new item.
IF OBJECT_ID('map.item') IS NULL
CREATE TABLE map.item (
    item_code varchar(20) PRIMARY KEY,
    supplier     nvarchar(100) NULL,
    category  nvarchar(50) NULL,
    added_at  datetime2(0) NOT NULL DEFAULT SYSUTCDATETIME()
);
IF OBJECT_ID('trk.sales') IS NULL
CREATE TABLE trk.sales (
    week_start date NOT NULL,
    store_code varchar(20) NOT NULL,
    item_code  varchar(20) NOT NULL REFERENCES map.item(item_code),
    units      decimal(18,3) NOT NULL,
    value      decimal(18,2) NOT NULL,
    PRIMARY KEY (week_start, store_code, item_code)
);
IF OBJECT_ID('trk.import_log') IS NULL
CREATE TABLE trk.import_log (
    import_id   int IDENTITY PRIMARY KEY,
    file_path   nvarchar(400) NOT NULL,
    status      varchar(10) NOT NULL DEFAULT 'running',
    row_count   int NULL,
    new_items   int NULL,
    message     nvarchar(2000) NULL,
    started_at  datetime2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
    finished_at datetime2(0) NULL
);
GO
