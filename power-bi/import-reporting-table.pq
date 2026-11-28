(fileName as text, columnTypes as list) as table =>
let
    Source = Csv.Document(
        File.Contents(ReportingFolder & (if Text.EndsWith(ReportingFolder, "\") then "" else "\") & fileName),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Headers, columnTypes, "en-GB")
in
    Types
