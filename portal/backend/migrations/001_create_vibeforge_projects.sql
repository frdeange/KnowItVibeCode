IF OBJECT_ID(N'dbo.VibeForgeProjects', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.VibeForgeProjects (
        ProjectId UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT PK_VibeForgeProjects PRIMARY KEY,
        OwnerId UNIQUEIDENTIFIER NOT NULL,
        Title NVARCHAR(120) NOT NULL,
        Description NVARCHAR(4000) NOT NULL
            CONSTRAINT DF_VibeForgeProjects_Description DEFAULT N'',
        Status NVARCHAR(32) NOT NULL
            CONSTRAINT DF_VibeForgeProjects_Status DEFAULT N'Draft',
        CreatedAt DATETIME2(3) NOT NULL
            CONSTRAINT DF_VibeForgeProjects_CreatedAt DEFAULT SYSUTCDATETIME(),
        UpdatedAt DATETIME2(3) NOT NULL
            CONSTRAINT DF_VibeForgeProjects_UpdatedAt DEFAULT SYSUTCDATETIME()
    );
END;

IF NOT EXISTS (
    SELECT 1
    FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.VibeForgeProjects')
      AND name = N'IX_VibeForgeProjects_Owner_UpdatedAt'
)
BEGIN
    CREATE INDEX IX_VibeForgeProjects_Owner_UpdatedAt
        ON dbo.VibeForgeProjects (OwnerId, UpdatedAt DESC);
END;
