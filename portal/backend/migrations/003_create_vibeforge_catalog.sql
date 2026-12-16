SET NOCOUNT ON;
SET XACT_ABORT ON;

BEGIN TRANSACTION;

IF OBJECT_ID(N'dbo.VibeForgeCatalogEntries', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.VibeForgeCatalogEntries (
        TenantId UNIQUEIDENTIFIER NOT NULL,
        CatalogEntryId UNIQUEIDENTIFIER NOT NULL,
        OwnerId UNIQUEIDENTIFIER NOT NULL,
        Title NVARCHAR(200) NOT NULL,
        SearchSummary NVARCHAR(2000) NOT NULL,
        VisibilityScope NVARCHAR(16) NOT NULL,
        PublicationStatus NVARCHAR(16) NOT NULL,
        CONSTRAINT PK_VibeForgeCatalogEntries PRIMARY KEY (TenantId, CatalogEntryId),
        CONSTRAINT CK_VibeForgeCatalogEntries_Visibility
            CHECK (VisibilityScope IN (N'organization', N'restricted')),
        CONSTRAINT CK_VibeForgeCatalogEntries_Status
            CHECK (PublicationStatus IN (N'pending', N'published', N'withdrawn')),
        CONSTRAINT CK_VibeForgeCatalogEntries_Title CHECK (LEN(TRIM(Title)) > 0),
        CONSTRAINT CK_VibeForgeCatalogEntries_SearchSummary CHECK (LEN(TRIM(SearchSummary)) > 0)
    );

    CREATE INDEX IX_VibeForgeCatalogEntries_Discovery
        ON dbo.VibeForgeCatalogEntries (TenantId, PublicationStatus);
END;

IF OBJECT_ID(N'dbo.VibeForgeCatalogDiscoveryGrants', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.VibeForgeCatalogDiscoveryGrants (
        TenantId UNIQUEIDENTIFIER NOT NULL,
        CatalogEntryId UNIQUEIDENTIFIER NOT NULL,
        GranteeUserId UNIQUEIDENTIFIER NOT NULL,
        CONSTRAINT PK_VibeForgeCatalogDiscoveryGrants
            PRIMARY KEY (TenantId, CatalogEntryId, GranteeUserId),
        CONSTRAINT FK_VibeForgeCatalogDiscoveryGrants_Entry
            FOREIGN KEY (TenantId, CatalogEntryId)
            REFERENCES dbo.VibeForgeCatalogEntries (TenantId, CatalogEntryId)
            ON DELETE CASCADE
    );
END;
GO

CREATE OR ALTER FUNCTION dbo.VibeForgeDiscoverableCatalog (
    @TenantId UNIQUEIDENTIFIER,
    @UserId UNIQUEIDENTIFIER
)
RETURNS TABLE
AS
RETURN (
    SELECT entry.TenantId, entry.CatalogEntryId, entry.Title, entry.SearchSummary
    FROM dbo.VibeForgeCatalogEntries AS entry
    WHERE entry.TenantId = @TenantId
      AND @UserId IS NOT NULL
      AND entry.PublicationStatus = N'published'
      AND (
          entry.VisibilityScope = N'organization'
          OR entry.OwnerId = @UserId
          OR EXISTS (
              SELECT 1
              FROM dbo.VibeForgeCatalogDiscoveryGrants AS grant_entry
              WHERE grant_entry.TenantId = entry.TenantId
                AND grant_entry.CatalogEntryId = entry.CatalogEntryId
                AND grant_entry.GranteeUserId = @UserId
          )
      )
);
GO

COMMIT TRANSACTION;
