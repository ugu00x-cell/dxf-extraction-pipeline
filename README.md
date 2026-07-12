# DXF Extraction Pipeline

[ezdxf](https://ezdxf.readthedocs.io/) を使用して、DXF（AutoCAD図面交換フォーマット）ファイルから
図形データを抽出・構造化・数量計算するための小さなパイプラインです。

本プロジェクトは、**CAD図面からの積算（数量拾い）自動化**に向けた初期プロトタイプです。
DXFの生の図形データを読み込み、構造化されたJSONに変換したうえで、シンプルなルールベースの
計算（壁面積・柱の本数・開口部の周長）を行い、手作業の積算業務を自動化する第一歩としています。

## スクリプト構成

| スクリプト | 役割 |
|---|---|
| `scripts/01_dxf_basic_extraction.py` | LINE・CIRCLE・LWPOLYLINE・TEXT・ARCの各図形を基本属性（レイヤー・座標・長さ・面積）付きで抽出し、種類別・レイヤー別のサマリーを表示したうえで、全結果をJSONとして保存します。 |
| `scripts/02_dxf_properties_to_json.py` | DXFのレイヤー定義（色・線種）と、統計情報（エンティティ数・総延長・総面積）を1つのJSONファイルに構造化します。 |
| `scripts/03_dxf_quantity_calc.py` | 積算業務を模したルールベースの数量計算を行います：壁面積（壁レイヤーの線の総延長 × 高さ）、柱の本数・断面積合計（円レイヤーのエンティティ）、開口部の周長合計（ポリラインレイヤーのエンティティ）。各結果には、計算根拠を示す説明文も含まれます。 |
| `scripts/04_labor_estimation.py` | 03番の数量計算結果に、`config/labor_rates.json` の歩掛（単価）を掛け合わせて工数（人時）を算出します。壁面積・柱・開口部それぞれの工数と合計工数を計算式付きで出力します。 |

## セットアップ

```bash
pip install -r requirements.txt
```

## 実行方法

各スクリプトは単独で実行可能です。デフォルトでは `sample_data/sample.dxf` を読み込みますが、
第1引数にパスを指定すれば任意のファイルを対象にできます。

```bash
python scripts/01_dxf_basic_extraction.py [path/to/file.dxf]
python scripts/02_dxf_properties_to_json.py [path/to/file.dxf]
python scripts/03_dxf_quantity_calc.py [path/to/file.dxf]
python scripts/04_labor_estimation.py [quantities.json] [labor_rates.json]
```

`04_labor_estimation.py` は03番の出力（`output/calculated_quantities.json`）を入力として使うため、
先に03番を実行しておく必要があります。

各スクリプトはコンソール/ログにサマリーを出力し、結果を `output/` 配下に保存します。

- `output/extracted_entities.json`
- `output/dxf_properties.json`
- `output/calculated_quantities.json`
- `output/labor_estimation.json`

## 出力フォーマット

**`extracted_entities.json`**（01番の出力）は、図形を種類別にグルーピングします。

```json
{
  "LINE": [
    {"type": "LINE", "layer": "Wall", "start": [0, 0], "end": [10, 0], "length": 10.0}
  ],
  "CIRCLE": [
    {"type": "CIRCLE", "layer": "Pillar", "center": [1, 1], "radius": 0.3, "area": 0.2827}
  ]
}
```

**`dxf_properties.json`**（02番の出力）は、レイヤー情報と統計情報をまとめます。

```json
{
  "file_name": "sample.dxf",
  "layers": {
    "Wall": {"color": 1, "linetype": "CONTINUOUS"}
  },
  "statistics": {
    "total_entities": 14,
    "entity_types": {"LINE": 5, "CIRCLE": 4},
    "total_line_length": 44.7425,
    "total_area": 1.591
  }
}
```

**`calculated_quantities.json`**（03番の出力）は、ルールベースの数量とその計算式を出力します。

```json
{
  "results": {
    "wall_area": {"total_length": 38.0, "height": 3.0, "calculated_area": 114.0, "unit": "m2"}
  },
  "details": [
    {"type": "wall_calculation", "formula": "Total length(38.0m) x Height(3.0m) = 114.0m2"}
  ]
}
```

**`labor_estimation.json`**（04番の出力）は、数量に歩掛を掛けた工数（人時）と計算式を出力します。

```json
{
  "results": {
    "wall_labor": {"quantity": 114.0, "unit_rate": 0.5, "hours": 57.0},
    "pillar_labor": {"quantity": 4, "unit_rate": 2.0, "hours": 8.0},
    "opening_labor": {"quantity": 5.8, "unit_rate": 0.3, "hours": 1.74},
    "total_hours": 66.74
  },
  "details": [
    {"type": "wall_labor", "formula": "114.0m2 x 0.5h/m2 = 57.0h"}
  ]
}
```

## 歩掛（単価）テーブル

`config/labor_rates.json` に、壁面積・柱・開口部それぞれの単位あたり人時を定義しています。
**ここに入っている数値はあくまで説明用の仮の値であり、実際の業界標準や実務データに基づくもの
ではありません。** 実運用時は、実際の工程データに合わせて書き換えてください。

## サンプルデータ

`sample_data/sample.dxf` は、ezdxfで生成した小さな間取り風の図面で、以下を含みます。

- `Wall` レイヤー：部屋の外周と間仕切りを表すLINEエンティティ
- `Pillar` レイヤー：構造柱を表すCIRCLEエンティティ
- `Opening` レイヤー：ドアと窓を表す閉じたLWPOLYLINEエンティティ
- `Annotation` レイヤー：部屋名のTEXTラベル
- `Detail` レイヤー：ARC（ドアの開閉軌跡など）

外部ダウンロードに依存せず、単体で完結しています。

## テスト

```bash
python -m pytest tests/ -v
```

各スクリプトの主要な抽出・計算関数について、正常系・境界値・異常系のテストを実施しています。
ezdxfで作成したインメモリのDXFドキュメントを使用しており、サンプルファイルには依存していません。

## 技術スタック

- Python 3.11
- [ezdxf](https://ezdxf.readthedocs.io/) — DXFの解析・生成
- pytest — テスト

## 今後の拡張案

- 抽出したエンティティ/レイヤーのJSONを、図面画像と合わせてLLM/VLMに渡し、曖昧なレイヤーの分類や
  不足属性（壁厚・材質など）を文脈から推定させる。
- 03番のルールエンジンを、レイヤー名の決め打ちではなく設定ファイル（YAML/JSON）化し、
  現場・図面の慣習ごとにコード変更なしで積算ルールを調整可能にする。
- DXFが存在しない場合の代替入力として、PDF図面（ラスタ/ベクタ）に対応し、
  コンピュータビジョンでエンティティを検出する。
- `config/labor_rates.json` の歩掛を実際の工程データに基づいて精緻化し、
  会社・工程ごとに複数の歩掛プロファイルを切り替えられるようにする。
