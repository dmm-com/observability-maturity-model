# 変更履歴

このファイルには、オブザーバビリティ成熟度モデル（成熟度モデルと改善アクションプラン）の各バージョンでの変更点を記録します。`csv/`、`pdf/`、およびモデルを説明するREADME.mdの記述の変更を対象とし、コントリビューションガイドの整備やリポジトリ運用のみの変更は記録しません。バージョンの付与ルールは[コントリビューションガイド](CONTRIBUTING.md)の「バージョン管理」を参照してください。

各バージョンは、Gitタグおよび[GitHub Releases](https://github.com/dmm-com/observability-maturity-model/releases)と対応しています。日付は、対応するPRをmainへマージした日（v1.0.0は初回コミットの日）です。

## [v1.5.0] - 2026-12-28

改善アクションプランの改善アクション3件を、成熟度モデルの各レベルの説明に合わせました。成熟度モデルの説明は変更しないため、評価結果は変わらず、v1.4.1 以前の評価結果と比較できます。変わるのは、判定したレベルから次のレベルへ進むために示す施策です。

- 開発・運用プロセスの整備と最適化：レベル4→レベル5の改善アクションを、AIによるコード解析と変更影響分析でリスクやバグを自動で検出し、レビューからデプロイまでを完全自動化する内容にした。「導入を検討」「段階的に推進」の表現を改め、振り返り（KPT等）の記述は同じ改善アクションに残した。同じ遷移の注意点メモには、自動化を段階的に拡げ、元に戻せる手段を用意する注意を加えた（[#25](https://github.com/dmm-com/observability-maturity-model/pull/25)）
- 開発・運用プロセスの整備と最適化：レベル2→レベル3の改善アクションに、自動テストの実行と、ステージング環境での本番デプロイ前の検証を含むCI/CDパイプラインの整備・改善を明記した（[#25](https://github.com/dmm-com/observability-maturity-model/pull/25)）
- データ収集と可視化：レベル4→レベル5の改善アクションに、収集・可視化の改善案の提案から適用までを自動化することを加えた（[#25](https://github.com/dmm-com/observability-maturity-model/pull/25)）
- 改善アクションプランのPDFを再生成。本文が1ページに収まるよう、列幅を調整した（[#25](https://github.com/dmm-com/observability-maturity-model/pull/25)）

## [v1.4.1] - 2026-12-28

- 成熟度モデルと改善アクションプランのPDFを再生成し、列幅を調整して本文の文字を大きくした。CSVの内容やレベルの判定基準に変更はない（[#24](https://github.com/dmm-com/observability-maturity-model/pull/24)）
- macOSの「プレビュー」では「自動」など一部の語を検索できないため、PDF内の検索にはChromeのPDFビューアまたはAcrobatを推奨

## [v1.4.0] - 2026-12-24

改善アクションプランの改善アクションを、成熟度モデルの各レベルの定義（説明）に合わせました。これまでは、到達先のレベルの定義と改善アクションが食い違っていたり、上のレベルの内容が下のレベルの改善アクションに置かれてレベルの順序が崩れていたりする箇所がありました。レベルの判定は成熟度モデルの説明に基づいて行うため、評価結果は変わらず、v1.3.0 以前の評価結果と比較できます。変わるのは、判定したレベルから次のレベルへ進むために示す施策です。

- データ収集と可視化：レベル3→レベル4の改善アクションに、データ収集・可視化のKPIの設定と測定を加えた（活用アクションから移動）（[#8](https://github.com/dmm-com/observability-maturity-model/pull/8)）
- 開発・運用プロセスの整備と最適化：レベル3→レベル4の改善アクションを、コード品質・リリースのKPIの測定とリリース後の監視にした。成果物の品質チェックポイントは活用アクションへ移動（[#9](https://github.com/dmm-com/observability-maturity-model/pull/9)）
- アラート最適化と障害対応：レベル3→レベル4の改善アクションをAIによる優先度付けと自動チューニングに、レベル4→レベル5を原因推定から対処アクションの実行までの自動化にした。深刻度分類（SEV）に応じた対応フローと異常兆候の検知は、それぞれ同じ遷移の活用アクションへ移動（[#10](https://github.com/dmm-com/observability-maturity-model/pull/10)）
- ユーザー行動の理解と最適化：KPIの設定と改善施策のPDCAをレベル2→レベル3の改善アクションへ移し、レベル3→レベル4を機械学習による分類・予測とUIの動的な最適化に、レベル4→レベル5を行動分析から施策適用までのフィードバックループの自動化にした。外した記述は前後の遷移の活用アクション・注意点メモへ移動（[#11](https://github.com/dmm-com/observability-maturity-model/pull/11)）
- 継続的な改善と最適化：目標（KPI）の設定と改善プロセスの明文化をレベル2→レベル3の改善アクションへ移し、レベル3→レベル4をKPI・ログデータによる改善サイクルの測定・評価にした。レベル4→レベル5の改善アクションの1文目（KPI達成状況や改善活動の効果を可視化・共有する場）は、レベル4の内容になるため、レベル3→レベル4の活用アクションへ移動。外した記述は前後の遷移の活用アクション・注意点メモへ移動。成熟度モデルのレベル4の具体例の「自動で改善ポイントを特定」を、レベル5と重なるため「分析結果から改善ポイントを特定」に修正（[#12](https://github.com/dmm-com/observability-maturity-model/pull/12)）
- 改善アクションプランの項目定義とREADMEに、レベルの判定は成熟度モデルの説明に基づいて行い、改善アクションは判定の基準ではないことを明記。活用アクションの項目定義も、「レベルアップの必須条件ではない」から「次のレベルの説明を満たすために最低限必要な実施事項（改善アクション）ではない」に修正
- 成熟度モデルのレベル定義（説明）、システムの信頼性管理、各評価項目のレベル1→レベル2は変更していない
- 成熟度モデルと改善アクションプランのPDFを再生成。成熟度モデルのPDFは、v1.2.1・v1.3.0 では v1.2.1 の表記修正が反映されておらず、CSVと表記が一部異なっていたため、あわせてCSVと一致させた

## [v1.3.0] - 2026-11-11

- 改善アクションプランの活用アクションから、改善アクションと重複する記述を削除（[#6](https://github.com/dmm-com/observability-maturity-model/pull/6)）

## [v1.2.1] - 2026-11-09

- 2つのCSVとPDFの表記ゆれ・文体・指示語・誤字（「制度定着」など）を修正し、改善アクションプランの用語を名称定義の「組織」に統一（[#5](https://github.com/dmm-com/observability-maturity-model/pull/5)）

## [v1.2.0] - 2026-07-15

- 成熟度モデルCSVの冒頭に、組織・チーム・プロジェクト・サービスの名称定義を追加し、PDFに反映（[#3](https://github.com/dmm-com/observability-maturity-model/pull/3)）

## [v1.1.0] - 2026-02-18

- 各成熟度レベルに定義名称（例: 「レベル5: 継続的最適化」）を追加し、READMEとPDFに反映（[#2](https://github.com/dmm-com/observability-maturity-model/pull/2)）

## [v1.0.0] - 2025-11-27

- 初回公開（成熟度モデルと改善アクションプランのCSV・PDF）

[v1.5.0]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.5.0
[v1.4.1]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.4.1
[v1.4.0]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.4.0
[v1.3.0]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.3.0
[v1.2.1]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.2.1
[v1.2.0]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.2.0
[v1.1.0]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.1.0
[v1.0.0]: https://github.com/dmm-com/observability-maturity-model/releases/tag/v1.0.0
