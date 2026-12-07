// Power Query (M). Create a text parameter ResultsFolder pointing to docs/results.
// Define the function below as LoadChannelCsv; invoke with the file name.
// Example: LoadChannelCsv("weekly.csv")
// Apply column data types explicitly after loading each query.
(file as text) as table =>
let
    Path = ResultsFolder & (if Text.EndsWith(ResultsFolder, "/") or Text.EndsWith(ResultsFolder, "\\") then "" else "/") & file,
    Source = Csv.Document(File.Contents(Path), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
in
    Headers
