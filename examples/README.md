# Grid counts • Software demo

[Download the CSV](grid-counts.csv) or choose **Import dataset → Try sample dataset → Import sample & view charts**. The app sends this file through its normal preview and import steps. It opens a histogram after import. Use **Compare observed and predicted** to inspect the differences.

Each row is a mathematical example. There are no patients, experiments or clinical predictions. For radius r from 1 to 12, count the integer pairs (x, y) for which x² + y² ≤ r². This counts square grid cells whose centers lie inside or on the disk. The second column is the nearest whole number to πr².

|Column|Meaning|Import mapping|
|---|---|---|
|observed|Exact count|Number, unit `cells`, metric|
|predicted|Rounded area|Number, unit `cells`|
|group|Radius label|Text, group|
|unit|Grid cells|Text, unit column|

The [generator](../myobench/sample.py) reproduces the CSV deterministically and checks the bundled bytes before download. The importer recognizes the original file even with Windows line endings. The demo is separate from the evidence catalog and uses the [project license](../LICENSE).
