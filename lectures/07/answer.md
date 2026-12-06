# 第7回 解答

## 演習

<!-- アカウント ID・メールアドレス・トークン・パスワード・画面の URL は書かないでください。`aws sts get-caller-identity` の `Arn` にはメールアドレスが含まれるので貼りません。plan は、problem.md の STEP 3 の手順 5 のコマンド（`terraform show -no-color day7.tfplan | sed ...`）の結果から貼ります。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 3 の plan の最後の行：Plan: 36 to add, 0 to change, 0 to destroy.
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
  # aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }

```

- STEP 4 の apply の最後の行：Apply complete! Resources: 36 added, 0 changed, 0 destroyed.
- STEP 4 の `cloudfront_distribution_id`：E3PRT6DA0IAW1J
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：HTTP/2 401（本文は {"message":"Unauthorized"}）
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-06T18:02:47.158000+00:00 2026/12/06/[$LATEST]7a8048f25df044e1b57ab3aa6446a62c Using model: us.amazon.nova-lite-v1:0
2026-12-06T18:02:48.298000+00:00 2026/12/06/[$LATEST]7a8048f25df044e1b57ab3aa6446a62c Bedrock response: {"output": {"message": {"content": [{"text": "クラウドとは、インターネットを通じて遠隔のサーバー上でデータやアプリケーションを管理・提供するサービスのことです。これにより、ユーザーは常時インターネットに接続さえしていれば、様々なデバイスからデータやアプリケーションへのアクセスが可能になります。クラウドは柔軟性とスケーラビリティを提供し、従来のローカルサーバーに依存するITインフラストラクチャから解放されます。"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 12, "outputTokens": 94, "totalTokens": 106, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-06T18:02:48.318000+00:00 2026/12/06/[$LATEST]7a8048f25df044e1b57ab3aa6446a62c REPORT RequestId: aacb658d-5be2-4471-84a6-31e939ee1421 Duration: 3025.10 ms Billed Duration: 3382 ms Memory Size: 128 MB Max Memory Used: 90 MB Init Duration: 356.05 ms

```

- 気づき・疑問：plan を読むと、Lambda に付く権限は bedrock:InvokeModel / InvokeModelWithResponseStream となっており、共有 Bedrock ロールへの sts:AssumeRole だけで、必要最小限になっていることが確認できた。apply では CloudFront の作成に約3分20秒かかり、ほかのリソースは数秒で終わった。ログイン前の API は API Gateway（Cognito の認可）の段階で 401 になり、Lambda は呼ばれない。初回の呼び出しはコールドスタート（Init Duration 356ms）の分だけ遅くなっていた。自分のアカウントの Bedrock がそのまま使えたため、共有 Bedrock への切り替えは起きなかった。



## 宿題

<!-- 基礎・実装・発展1・発展2の順に進め、できたところまで書いて提出します。 -->

- どこまで進んだか：基礎 / 実装
- やったこと：Terraform で simplechat を自分の AWS アカウントに初回デプロイし、公開 URL からログインして質問・回答を確認した。ログイン前の API が 401 になることと、CloudWatch Logs で使ったモデル・トークン数・実行時間を確認し、推論の月額を試算した（基礎）。続けて、モデルを Nova Lite から Nova Micro に変えて plan の差分を読んでから再デプロイし、同じ質問で前後を比べたあと、元に戻した（実装）。
- 基礎の記録（動作・公開範囲・構成・月額試算。実装・発展1・発展2 は下の欄に書きます）：
  - 動作：「クラウドとは何？3行で説明して」と質問。モデルは us.amazon.nova-lite-v1:0（自分のアカウントの Bedrock）、入力 12 / 出力 94 トークン、Lambda の Duration は 3,025ms（うちコールドスタートの Init Duration が 356ms。ログの時刻差から見ると、Bedrock の応答は約1.1秒）。stopReason は end_turn で、回答は途中で切れていない。
  - 公開範囲：画面（CloudFront）の URL は誰でも開けるが、ログインできるのは allowed_emails に登録した自分のアドレスだけ。画面からのサインアップはできない（Cognito の allow_admin_create_user_only = true）。API は、ログインで得た Cognito のトークンがないと 401 になり、Lambda も Bedrock も呼ばれない。画面ファイルの S3 バケットは一般公開をブロックし、CloudFront（OAC）経由でのみ読める。
  - 構成（terraform state list で確認）：
    - 画面の配信：aws_cloudfront_distribution.website、aws_cloudfront_origin_access_control.website
    - 画面ファイルの保存：aws_s3_bucket.website、aws_s3_object.frontend / index_html / config_js
    - 利用者の認証：aws_cognito_user_pool.chatbot、aws_cognito_user_pool_client.chatbot、aws_cognito_user.allowed[0]
    - API の入口：aws_api_gateway_rest_api.chatbot、aws_api_gateway_authorizer.cognito、aws_api_gateway_method.chat_post、aws_api_gateway_stage.prod など
    - アプリの処理：aws_lambda_function.chat、aws_iam_role.chat_lambda
    - 回答の生成：aws_iam_role_policy.chat_lambda_bedrock（Bedrock を呼ぶ権限）と、Lambda の環境変数 MODEL_ID
    - ログ：aws_cloudwatch_log_group.chat_lambda（保存期間 7 日）
  - 月額試算（推論のみ。Amazon Nova Lite、入力 $0.06・出力 $0.24 / 100万トークン）：
    - 前提：利用者 100 人 × 1 日 10 回 × 20 日 = 20,000 回/月
    - ① 今回の実測（入力 12・出力 94）のままの場合：20,000 ×（12 × 0.06 + 94 × 0.24）/ 1,000,000 ≒ $0.47/月
    - ② 会話の履歴を含めて長くなる場合（入力 500・出力 300 と仮定）：20,000 ×（500 × 0.06 + 300 × 0.24）/ 1,000,000 ≒ $2.04/月
    - 会話を続けると、それまでのやりとりが入力に含まれるので、入力トークンは回を重ねるほど増える。Lambda・API Gateway・CloudFront・S3・CloudWatch Logs の料金は別にかかる（無料利用枠を引く前の金額で見積もる必要がある）。
- AI ツールを使った箇所と、自分で確かめた範囲：エラー（AWS CLI のウィンドウサイズ、認証情報の消失）の対処、answer.md の文章で、構成内容などの情報が足りているかを確認するために Claude を使った。コマンドの実行、plan の件数・作られるリソース・権限の確認、画面からのログインと回答、401 の確認、ログの数値は自分で実行して確かめた。
- 気づき・疑問：IaC で plan を先に読めるので、何が作られるか（36 件、削除なし）を適用前に確かめられるのが安心だった。月額試算では、推論の費用はモデルの単価だけでなく、会話の履歴で入力トークンが増える点に注意が必要だと感じた。


### 実装 の記録

<!-- 実装まで進んだら書きます。 -->

- 変更したところと理由：`terraform.tfvars` の `model_id` を `us.amazon.nova-lite-v1:0` から `us.amazon.nova-micro-v1:0` に変えた。より安いモデル（単価は Lite の約6割）にしたとき、短い質問への回答の品質・速度・費用がどう変わるかを確かめた。
- plan の差分（最後の行と、変わるリソース）：`Plan: 0 to add, 1 to change, 0 to destroy.`。変わるのは `aws_lambda_function.chat` の update in-place だけで、環境変数 `"MODEL_ID" = "us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"`（もう1つの環境変数 SHARED_BEDROCK_ROLE_ARN は変化なし）。Outputs の model_id も同じく変わる。削除や置き換えはない。
- 変更の前後の結果（同じ質問での違い）：質問は「クラウドとは何？3行で説明して」。各モデルで2回ずつ送り、2回目は同じ会話の続き。
| | 入力/出力トークン | Duration | Bedrock の応答（ログの時刻差） |
|---|---|---|---|
| Lite（変更前）1回目 | 12 / 94 | 3,025ms（コールドスタート、Init 356ms） | 約1.14秒 |
| Micro 1回目 | 12 / 85 | 2,944ms（コールドスタート、Init 371ms） | 約1.07秒 |
| Micro 2回目 | 114 / 75 | 722ms | 約0.72秒 |
| Lite（戻した後）1回目 | 12 / 112 | 3,031ms（コールドスタート、Init 279ms） | 約1.21秒 |
| Lite（戻した後）2回目 | 140 / 109 | 975ms | 約0.96秒 |

  - 回答はどちらも3文で、stopReason はすべて end_turn。短い説明なら Micro でも品質はほぼ同等だった（Micro のほうがやや短く、Lite は IaaS・PaaS・SaaS など少し詳しく書く傾向）
  - ウォーム時（2回目）の Duration は Micro 722ms、Lite 975ms で、Micro のほうが約25%速かった（各1回ずつの比較なので傾向として見る）
  - 変更直後の1回目は、環境変数が変わって Lambda の実行環境が作り直されるため、どちらもコールドスタートで約3秒かかった。このうち Bedrock の応答は約1秒で、残りは起動と初期化の時間
  - 2回目は1回目のやりとりが履歴として入力に入るため、入力トークンが 12 → 114（Micro）／140（Lite）に増えた
  - 同じ Lite・同じ質問でも、出力は 94 と 112 トークンで毎回変わった（temperature 0.7 による生成のぶれ）
  - 推論の月額（20,000回/月、1回目の実測トークン）：Lite 約 $0.47 → Micro 約 $0.25。入力500・出力300と仮定すると Lite 約 $2.04 → Micro 約 $1.19（Micro は入力 $0.035・出力 $0.14 / 100万トークン）
- 戻し方と、戻した結果：`terraform.tfvars` は Git の管理外で `git restore` では戻らないため、`model_id` を手で `us.amazon.nova-lite-v1:0` に書き戻し、`terraform plan -out=day7.tfplan` で差分が `MODEL_ID` の micro → lite の1件だけ（`Plan: 0 to add, 1 to change, 0 to destroy.`）であることを確かめてから `terraform apply day7.tfplan` で適用した（`Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`）。画面から同じ質問を送り、ログの `Using model: us.amazon.nova-lite-v1:0` で元に戻ったことを確認した。

### 発展1 の記録

<!-- 発展1 まで進んだら書きます。API キーは書きません。 -->

- 接続先と、使ったモデル：
- API の仕様（認証・リクエストとレスポンスの形）：
- API キーの渡し方：
- 観測した失敗と、その原因・修正の根拠：
- 動作の結果（Lambda のログなど）：
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）：

### 発展2 の記録

<!-- 発展2 まで進んだら書きます。plan やログは、必要な部分を貼り付けてかまいません（アカウント ID・メールアドレスは伏せます。plan は STEP 3 の手順 5 のコマンドの結果から貼ります）。 -->

- 2-1 判断の基準（Green を出す前に決めたもの）：
- 2-1 Green の変更：
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：
- 2-1 切り替えたか、切り戻したか、その理由：
- 2-1 切り戻しにかかった時間：
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：
- 2-2 使った AI と、指示（貼り付け）：
- 2-2 ① デプロイの報告と、自分の判断：
- 2-2 ② カナリアの状況の報告と、自分の判断：
- 2-2 ③ 切り替えの報告と、自分の判断：
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：

## 片付け

<!-- 宿題まで書き終え、もう AWS を使わないと決めたときに片付けて、この欄を書いて push します。
     期限を過ぎても発展を続ける場合は「後で行う」を選んで予定の時期を書き、片付けたらこの欄を書き直して push します。 -->

- 片付けの状況：済
- `terraform destroy` の最後の行：Destroy complete! Resources: 36 destroyed.
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：simplechat-tfstate-<ACCOUNT_ID>-us-east-1 を削除しました。
