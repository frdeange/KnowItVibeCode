SET XACT_ABORT ON;

IF OBJECT_ID(N'dbo.CatalogEntry', N'U') IS NOT NULL
   OR OBJECT_ID(N'dbo.CatalogEntryPermission', N'U') IS NOT NULL
   OR OBJECT_ID(N'dbo.CatalogEntryEmbedding', N'U') IS NOT NULL
BEGIN
    THROW 51000, 'Initial catalog schema already exists; refusing to overwrite it.', 1;
END;

BEGIN TRANSACTION;

CREATE TABLE dbo.CatalogEntry (
    CatalogEntryId uniqueidentifier NOT NULL
        CONSTRAINT DF_CatalogEntry_CatalogEntryId DEFAULT NEWSEQUENTIALID(),
    OwnerEntraObjectId uniqueidentifier NOT NULL,
    Title nvarchar(200) NOT NULL,
    SearchText nvarchar(4000) NOT NULL,
    ConfirmedBriefJson nvarchar(max) NOT NULL,
    RepositoryUrl nvarchar(2048) NULL,
    PublicationStatus varchar(16) NOT NULL
        CONSTRAINT DF_CatalogEntry_PublicationStatus DEFAULT 'pending',
    VisibilityScope varchar(16) NOT NULL
        CONSTRAINT DF_CatalogEntry_VisibilityScope DEFAULT 'private',
    CreatedAtUtc datetime2(7) NOT NULL
        CONSTRAINT DF_CatalogEntry_CreatedAtUtc DEFAULT SYSUTCDATETIME(),
    UpdatedAtUtc datetime2(7) NOT NULL
        CONSTRAINT DF_CatalogEntry_UpdatedAtUtc DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_CatalogEntry PRIMARY KEY (CatalogEntryId),
    CONSTRAINT CK_CatalogEntry_ConfirmedBriefJson CHECK (ISJSON(ConfirmedBriefJson) = 1),
    CONSTRAINT CK_CatalogEntry_PublicationStatus
        CHECK (PublicationStatus IN ('pending', 'published', 'withdrawn')),
    CONSTRAINT CK_CatalogEntry_VisibilityScope
        CHECK (VisibilityScope IN ('private', 'organization', 'restricted'))
);

CREATE INDEX IX_CatalogEntry_Search
    ON dbo.CatalogEntry (PublicationStatus, VisibilityScope);

CREATE TABLE dbo.CatalogEntryPermission (
    CatalogEntryId uniqueidentifier NOT NULL,
    PrincipalType varchar(8) NOT NULL,
    PrincipalObjectId uniqueidentifier NOT NULL,
    GrantedByEntraObjectId uniqueidentifier NOT NULL,
    GrantedAtUtc datetime2(7) NOT NULL
        CONSTRAINT DF_CatalogEntryPermission_GrantedAtUtc DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_CatalogEntryPermission
        PRIMARY KEY (CatalogEntryId, PrincipalType, PrincipalObjectId),
    CONSTRAINT FK_CatalogEntryPermission_CatalogEntry
        FOREIGN KEY (CatalogEntryId) REFERENCES dbo.CatalogEntry (CatalogEntryId)
        ON DELETE CASCADE,
    CONSTRAINT CK_CatalogEntryPermission_PrincipalType
        CHECK (PrincipalType IN ('user', 'group'))
);

CREATE INDEX IX_CatalogEntryPermission_Principal
    ON dbo.CatalogEntryPermission (PrincipalType, PrincipalObjectId, CatalogEntryId);

CREATE TABLE dbo.CatalogEntryEmbedding (
    CatalogEntryId uniqueidentifier NOT NULL,
    Embedding vector(1536) NOT NULL,
    ModelDeployment nvarchar(128) NOT NULL,
    ModelVersion nvarchar(64) NOT NULL,
    SourceHash binary(32) NOT NULL,
    GeneratedAtUtc datetime2(7) NOT NULL
        CONSTRAINT DF_CatalogEntryEmbedding_GeneratedAtUtc DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_CatalogEntryEmbedding PRIMARY KEY (CatalogEntryId),
    CONSTRAINT FK_CatalogEntryEmbedding_CatalogEntry
        FOREIGN KEY (CatalogEntryId) REFERENCES dbo.CatalogEntry (CatalogEntryId)
        ON DELETE CASCADE
);

COMMIT TRANSACTION;
