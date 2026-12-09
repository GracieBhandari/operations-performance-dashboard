// =====================================================================
// Power Query (M) - Orders query
// How to use: Power BI Desktop > Home > Transform data > New Source >
//   Blank Query > Advanced Editor > paste this > change FilePath.
//
// This repeats the Python cleaning INSIDE Power BI, starting from the RAW
// file, so you can see each step in the "Applied Steps" pane. Every line
// below is one step you could also do by clicking buttons.
// =====================================================================
let
    FilePath = "C:\Projects\operations-performance-dashboard\data\raw\orders.csv",

    // 1. Connect to the CSV file
    Source = Csv.Document(File.Contents(FilePath), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),

    // 2. Use the first row as column headers  (button: Use First Row as Headers)
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),

    // 3. Remove exact duplicate rows  (button: Remove Rows > Remove Duplicates)
    RemovedDuplicates = Table.Distinct(PromotedHeaders),

    // 4. Trim spaces and fix capitalisation  (Transform > Format > Trim / Capitalize Each Word)
    Trimmed = Table.TransformColumns(RemovedDuplicates, {
        {"Status", each Text.Proper(Text.Trim(_)), type text},
        {"Region", each Text.Proper(Text.Trim(_)), type text}}),

    // 5. Missing employee -> "UNASSIGNED"  (button: Replace Values)
    FixedEmployee = Table.ReplaceValue(Trimmed, "", "UNASSIGNED", Replacer.ReplaceValue, {"EmployeeID"}),

    // 5b. Empty text -> real null (blank) so type conversion does not error
    BlanksToNull = Table.ReplaceValue(FixedEmployee, "", null, Replacer.ReplaceValue, {"CompletedDate", "OrderRevenue"}),

    // 6. Set data types. Dates come in two formats, so parse with en-US culture,
    //    which understands both 2025-08-22 and 08/22/2025.
    Typed = Table.TransformColumnTypes(BlanksToNull, {
        {"OrderDate", type date}, {"CompletedDate", type date},
        {"HandlingHours", type number}, {"MaterialCost", Currency.Type},
        {"StaffCost", Currency.Type}, {"OrderRevenue", Currency.Type}}, "en-US"),

    // 7. Negative hours -> positive  (Transform > Scientific > Absolute Value)
    AbsHours = Table.TransformColumns(Typed, {{"HandlingHours", Number.Abs, type number}}),

    // 8. Flag + cap outliers ( > 40 hours )
    FlagOutlier = Table.AddColumn(AbsHours, "HoursImputed", each if [HandlingHours] > 40 then "Y" else "N", type text),
    CapOutlier = Table.ReplaceValue(FlagOutlier, each [HandlingHours],
        each if [HandlingHours] > 40 then null else [HandlingHours], Replacer.ReplaceValue, {"HandlingHours"}),

    // 9. Completed before Ordered -> clear the completion date and flag
    FlagDate = Table.AddColumn(CapOutlier, "DateIssue",
        each if [CompletedDate] <> null and [CompletedDate] < [OrderDate] then "Y" else "N", type text),
    FixDate = Table.ReplaceValue(FlagDate, each [CompletedDate],
        each if [DateIssue] = "Y" then null else [CompletedDate], Replacer.ReplaceValue, {"CompletedDate"}),

    // 10. Missing revenue_amt amount -> pricing rule
    FixBill = Table.ReplaceValue(FixDate, each [OrderRevenue],
        each if [OrderRevenue] = null then Number.Round(([HandlingHours] ?? 0) * 145 + [MaterialCost] * 1.25, 2) else [OrderRevenue],
        Replacer.ReplaceValue, {"OrderRevenue"}),

    // 11. Custom columns (Add Column > Custom Column)
    AddDays = Table.AddColumn(FixBill, "DaysToComplete",
        each if [CompletedDate] = null then null else Duration.Days([CompletedDate] - [OrderDate]), Int64.Type),
    AddSLA = Table.AddColumn(AddDays, "SLATargetDays", each
        if [OrderType] = "Same-Day" then 1
        else if [OrderType] = "Express" then 2
        else if [OrderType] = "Bulk" then 10
        else 5, Int64.Type),
    AddMetSLA = Table.AddColumn(AddSLA, "MetSLA",
        each if [DaysToComplete] = null then null else if [DaysToComplete] <= [SLATargetDays] then "Y" else "N", type text),
    AddMargin = Table.AddColumn(AddMetSLA, "GrossMargin",
        each [OrderRevenue] - [StaffCost] - [MaterialCost], Currency.Type)
in
    AddMargin

// NOTE: In Power Query the outlier hours are set to null here (simpler than
// the Python median replacement): Python imputes a median, while Power Query
// blanks and flags the value so the business can review it.
