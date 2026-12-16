SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @Tenant UNIQUEIDENTIFIER = NEWID(), @OtherTenant UNIQUEIDENTIFIER = NEWID(),
        @Employee UNIQUEIDENTIFIER = NEWID(), @OtherEmployee UNIQUEIDENTIFIER = NEWID();
DECLARE @Public UNIQUEIDENTIFIER = NEWID(), @Granted UNIQUEIDENTIFIER = NEWID(),
        @Hidden UNIQUEIDENTIFIER = NEWID(), @Pending UNIQUEIDENTIFIER = NEWID(),
        @Withdrawn UNIQUEIDENTIFIER = NEWID(), @Owned UNIQUEIDENTIFIER = NEWID();

BEGIN TRANSACTION;

INSERT dbo.VibeForgeCatalogEntries
    (TenantId, CatalogEntryId, OwnerId, Title, SearchSummary, VisibilityScope, PublicationStatus)
VALUES
    (@Tenant, @Public, @OtherEmployee, N'Public', N'Synthetic summary', N'organization', N'published'),
    (@Tenant, @Granted, @OtherEmployee, N'Granted', N'Synthetic summary', N'restricted', N'published'),
    (@Tenant, @Hidden, @OtherEmployee, N'Hidden', N'Synthetic summary', N'restricted', N'published'),
    (@Tenant, @Pending, @Employee, N'Pending', N'Synthetic summary', N'organization', N'pending'),
    (@Tenant, @Withdrawn, @Employee, N'Withdrawn', N'Synthetic summary', N'organization', N'withdrawn'),
    (@Tenant, @Owned, @Employee, N'Owned', N'Synthetic summary', N'restricted', N'published'),
    (@OtherTenant, @Public, @Employee, N'Other tenant', N'Synthetic summary', N'organization', N'published'),
    (@OtherTenant, @Hidden, @OtherEmployee, N'Other grant', N'Synthetic summary', N'restricted', N'published');

INSERT dbo.VibeForgeCatalogDiscoveryGrants (TenantId, CatalogEntryId, GranteeUserId)
VALUES (@Tenant, @Granted, @Employee), (@OtherTenant, @Hidden, @Employee);

DECLARE @Actual TABLE (TenantId UNIQUEIDENTIFIER, CatalogEntryId UNIQUEIDENTIFIER);
INSERT @Actual SELECT TenantId, CatalogEntryId FROM dbo.VibeForgeDiscoverableCatalog(@Tenant, @Employee);

IF (SELECT COUNT(*) FROM @Actual) <> 3
    OR EXISTS (SELECT 1 FROM @Actual WHERE TenantId <> @Tenant
               OR CatalogEntryId NOT IN (@Public, @Granted, @Owned))
    THROW 51000, 'Unexpected catalog results for the employee.', 1;

DELETE FROM dbo.VibeForgeCatalogDiscoveryGrants
WHERE TenantId = @Tenant AND CatalogEntryId = @Granted AND GranteeUserId = @Employee;

IF EXISTS (SELECT 1 FROM dbo.VibeForgeDiscoverableCatalog(@Tenant, @Employee)
           WHERE CatalogEntryId = @Granted)
    THROW 51000, 'A revoked discovery grant remained effective.', 1;

IF EXISTS (SELECT 1 FROM dbo.VibeForgeDiscoverableCatalog(@Tenant, NULL))
    THROW 51000, 'Catalog discovery returned results without an employee.', 1;

ROLLBACK TRANSACTION;
SELECT N'Catalog visibility passed; synthetic rows rolled back.' AS Result;
