// Simplest option: load the CLEAN file that Python produced.
// Use this one for Customers and Employees too (just change the file name).
let
    Source = Csv.Document(File.Contents("C:\Projects\operations-performance-dashboard\data\clean\orders_clean.csv"),
             [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"OrderDate", type date}, {"CompletedDate", type date}, {"HandlingHours", type number},
        {"MaterialCost", Currency.Type}, {"StaffCost", Currency.Type}, {"OrderRevenue", Currency.Type},
        {"DaysToComplete", type number}, {"SLATargetDays", Int64.Type}, {"GrossMargin", Currency.Type}})
in
    Typed
