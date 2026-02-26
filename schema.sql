-- ================================================
-- Legacy CustomerDB Schema Dump
-- SQL Server 2012 Compatible
-- ================================================

USE [CustomerDB]
GO

-- ❌ No schema namespacing, everything in dbo
-- ❌ No foreign key constraints enforced
-- ❌ Columns added over years with inconsistent naming

CREATE TABLE [dbo].[Customers] (
    [CustomerId]    INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    [Name]          VARCHAR(255)  NOT NULL,
    [Email]         VARCHAR(255)  NULL,
    [Address]       VARCHAR(500)  NULL,
    [Phone]         VARCHAR(50)   NULL,
    [IsActive]      BIT           DEFAULT 1,
    [IsDeleted]     BIT           DEFAULT 0,      -- ❌ Redundant with IsActive
    [Tier]          VARCHAR(50)   NULL,            -- ❌ No lookup table, free text
    [DiscountRate]  DECIMAL(5,2)  DEFAULT 0,
    [CreatedAt]     DATETIME      DEFAULT GETDATE(),
    [UpdatedAt]     DATETIME      NULL,
    [created_date]  DATETIME      NULL,            -- ❌ Duplicate of CreatedAt (added later)
    [CustomerCode]  VARCHAR(20)   NULL,            -- ❌ No unique constraint
    [Notes]         TEXT          NULL,            -- ❌ Deprecated TEXT type
    [LegacyId]      INT           NULL             -- ❌ Unmaintained migration artifact
)

CREATE TABLE [dbo].[Orders] (
    [OrderId]           INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    [CustomerId]        INT           NOT NULL,     -- ❌ No FK constraint
    [Total]             DECIMAL(10,2) NOT NULL,
    [TaxAmount]         DECIMAL(10,2) NULL,         -- ❌ Sometimes populated, sometimes null
    [DiscountApplied]   DECIMAL(5,2)  DEFAULT 0,
    [Date]              DATETIME      DEFAULT GETDATE(),
    [OrderDate]         DATETIME      NULL,         -- ❌ Duplicate of Date
    [Status]            VARCHAR(50)   NULL,         -- ❌ Free text status, no enum/lookup
    [IsDeleted]         BIT           DEFAULT 0,
    [InvoiceSent]       BIT           DEFAULT 0,
    [InvoiceSentAt]     DATETIME      NULL,
    [ProcessedBy]       VARCHAR(100)  NULL,         -- ❌ Stores username as string, no FK to Users
    [Metadata]          VARCHAR(MAX)  NULL          -- ❌ JSON blob stored in VARCHAR
)

CREATE TABLE [dbo].[Products] (
    [ProductId]     INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    [Name]          VARCHAR(255)  NOT NULL,
    [Price]         DECIMAL(10,2) NOT NULL,
    [Stock]         INT           DEFAULT 0,
    [CategoryId]    INT           NULL,            -- ❌ References Categories table that no longer exists
    [IsActive]      BIT           DEFAULT 1,
    [SKU]           VARCHAR(100)  NULL,
    [product_sku]   VARCHAR(100)  NULL             -- ❌ Duplicate column from an old migration
)

CREATE TABLE [dbo].[OrderItems] (
    [ItemId]        INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    [OrderId]       INT           NOT NULL,        -- ❌ No FK constraint
    [ProductId]     INT           NOT NULL,        -- ❌ No FK constraint
    [Quantity]      INT           NOT NULL,
    [UnitPrice]     DECIMAL(10,2) NOT NULL,
    [Discount]      DECIMAL(5,2)  DEFAULT 0
)

-- ❌ Stored procedure with hardcoded business rules
CREATE PROCEDURE [dbo].[sp_GetCustomerReport]
    @StartDate DATETIME,
    @EndDate   DATETIME
AS
BEGIN
    -- ❌ SELECT * 
    SELECT *
    FROM Customers c
    JOIN Orders o ON o.CustomerId = c.CustomerId
    WHERE o.Date BETWEEN @StartDate AND @EndDate
    AND c.IsDeleted = 0
    AND o.IsDeleted = 0
    -- ❌ Hardcoded VIP logic in stored procedure
    AND (c.Tier = 'VIP' OR o.Total > 1000)
    ORDER BY o.Date DESC
END
GO

-- ❌ No indexes on foreign key columns
-- ❌ No indexes on commonly filtered columns (IsActive, IsDeleted, Date)

-- The following index exists but is a duplicate
CREATE INDEX IX_Customers_Email ON [dbo].[Customers]([Email])
CREATE INDEX IX_Customers_EmailAddress ON [dbo].[Customers]([Email])  -- ❌ Duplicate index
