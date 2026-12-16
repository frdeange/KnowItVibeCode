SET NOCOUNT ON;

IF OBJECT_ID(N'dbo.VibeForgeConversations', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.VibeForgeConversations (
        ConversationId UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT PK_VibeForgeConversations PRIMARY KEY,
        TenantId UNIQUEIDENTIFIER NOT NULL,
        OwnerId UNIQUEIDENTIFIER NOT NULL,
        Version INT NOT NULL,
        MessagesJson NVARCHAR(MAX) NOT NULL,
        BriefJson NVARCHAR(MAX) NOT NULL,
        CreatedAt DATETIME2(3) NOT NULL,
        UpdatedAt DATETIME2(3) NOT NULL
    );
END;
