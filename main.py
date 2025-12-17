"""
DynamoDB マルチ属性複合キーのデモ

このスクリプトは、DynamoDBのグローバルセカンダリインデックス（GSI）で
最大8つの属性（パーティションキー4つ + ソートキー4つ）を使用する
マルチ属性複合キー機能を実証します。

ブログ記事の参照:
https://aws.amazon.com/jp/blogs/news/multi-key-support-for-global-secondary-index-in-amazon-dynamodb/
"""

import os
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError


# DynamoDB クライアントの設定
def get_dynamodb_client():
    """DynamoDB クライアントを取得"""
    profile_name = os.environ.get("AWS_PROFILE")

    if profile_name:
        print(f"☁️  AWS DynamoDB を使用 (プロファイル: {profile_name})")
        session = boto3.Session(profile_name=profile_name)
        return session.client("dynamodb", region_name="ap-northeast-1")
    else:
        print("☁️  AWS DynamoDB を使用 (デフォルトプロファイル)")
        return boto3.client("dynamodb", region_name="ap-northeast-1")


def get_dynamodb_resource():
    """DynamoDB リソースを取得"""
    profile_name = os.environ.get("AWS_PROFILE")

    if profile_name:
        session = boto3.Session(profile_name=profile_name)
        return session.resource("dynamodb", region_name="ap-northeast-1")
    else:
        return boto3.resource("dynamodb", region_name="ap-northeast-1")


def create_orders_table(client, table_name: str = "orders-table"):
    """
    マルチ属性複合キーを持つGSIを備えた注文テーブルを作成

    ベーステーブル:
    - PK: order_id (S)

    GSI: OrdersByStatusDateAmount
    - PK: customer_id (S)
    - SK1: status (S) - 等価条件
    - SK2: order_date (S) - 等価条件
    - SK3: amount (N) - 範囲条件可能
    """
    try:
        print(f"\n🔨 テーブル '{table_name}' を作成中...")

        response = client.create_table(
            TableName=table_name,
            # 属性定義：キーとして使用される属性のみ定義
            AttributeDefinitions=[
                {"AttributeName": "order_id", "AttributeType": "S"},
                {"AttributeName": "customer_id", "AttributeType": "S"},
                {"AttributeName": "status", "AttributeType": "S"},
                {"AttributeName": "order_date", "AttributeType": "S"},
                {"AttributeName": "amount", "AttributeType": "N"},
            ],
            # ベーステーブルのキースキーマ
            KeySchema=[
                {"AttributeName": "order_id", "KeyType": "HASH"}  # パーティションキー
            ],
            # グローバルセカンダリインデックス（GSI）
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "OrdersByStatusDateAmount",
                    "KeySchema": [
                        # パーティションキー
                        {"AttributeName": "customer_id", "KeyType": "HASH"},
                        # ソートキー1: ステータス
                        {"AttributeName": "status", "KeyType": "RANGE"},
                        # ソートキー2: 注文日
                        {"AttributeName": "order_date", "KeyType": "RANGE"},
                        # ソートキー3: 金額
                        {"AttributeName": "amount", "KeyType": "RANGE"},
                    ],
                    "Projection": {
                        "ProjectionType": "ALL"  # 全属性を射影
                    },
                    "ProvisionedThroughput": {
                        "ReadCapacityUnits": 5,
                        "WriteCapacityUnits": 5,
                    },
                }
            ],
            BillingMode="PROVISIONED",
            ProvisionedThroughput={
                "ReadCapacityUnits": 5,
                "WriteCapacityUnits": 5,
            },
        )

        print(f"✅ テーブル '{table_name}' の作成を開始しました")
        print(f"   テーブルステータス: {response['TableDescription']['TableStatus']}")

        # テーブルがアクティブになるまで待機
        waiter = client.get_waiter("table_exists")
        print("⏳ テーブルがアクティブになるまで待機中...")
        waiter.wait(TableName=table_name)
        print("✅ テーブルがアクティブになりました")

        return True

    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceInUseException":
            print(f"ℹ️  テーブル '{table_name}' は既に存在します")
            return True
        else:
            print(f"❌ エラー: {e}")
            return False


def insert_sample_data(resource, table_name: str = "orders-table"):
    """サンプルの注文データを挿入"""
    table = resource.Table(table_name)

    print(f"\n📝 サンプルデータを '{table_name}' に挿入中...")

    # サンプル注文データ
    orders = [
        {
            "order_id": "ORD-001",
            "customer_id": "1A2B3C",
            "status": "PENDING",
            "order_date": "2025-11-04",
            "amount": Decimal("150.50"),
            "acc_type": "PREMIUM",
            "org_id": "ORG-100",
            "items": ["item1", "item2"],
        },
        {
            "order_id": "ORD-002",
            "customer_id": "1A2B3C",
            "status": "PENDING",
            "order_date": "2025-11-04",
            "amount": Decimal("75.25"),
            "acc_type": "PREMIUM",
            "org_id": "ORG-100",
            "items": ["item3"],
        },
        {
            "order_id": "ORD-003",
            "customer_id": "1A2B3C",
            "status": "PENDING",
            "order_date": "2025-11-05",
            "amount": Decimal("200.00"),
            "acc_type": "PREMIUM",
            "org_id": "ORG-100",
            "items": ["item4", "item5", "item6"],
        },
        {
            "order_id": "ORD-004",
            "customer_id": "1A2B3C",
            "status": "COMPLETED",
            "order_date": "2025-11-03",
            "amount": Decimal("50.00"),
            "acc_type": "PREMIUM",
            "org_id": "ORG-100",
            "items": ["item7"],
        },
        {
            "order_id": "ORD-005",
            "customer_id": "1A2B3C",
            "status": "COMPLETED",
            "order_date": "2025-11-02",
            "amount": Decimal("300.75"),
            "acc_type": "PREMIUM",
            "org_id": "ORG-100",
            "items": ["item8", "item9"],
        },
        {
            "order_id": "ORD-006",
            "customer_id": "4D5E6F",
            "status": "PENDING",
            "order_date": "2025-11-04",
            "amount": Decimal("99.99"),
            "acc_type": "STANDARD",
            "org_id": "ORG-200",
            "items": ["item10"],
        },
        {
            "order_id": "ORD-007",
            "customer_id": "4D5E6F",
            "status": "SHIPPED",
            "order_date": "2025-11-04",
            "amount": Decimal("125.00"),
            "acc_type": "STANDARD",
            "org_id": "ORG-200",
            "items": ["item11", "item12"],
        },
    ]

    for order in orders:
        table.put_item(Item=order)
        print(f"   ✓ {order['order_id']} を挿入しました")

    print(f"✅ {len(orders)} 件の注文を挿入しました")


def query_pattern_1_all_for_customer(resource, table_name: str = "orders-table"):
    """
    クエリパターン1: 顧客の全注文を取得

    KeyConditionExpression:
    - customer_id = '1A2B3C'
    """
    table = resource.Table(table_name)

    print("\n" + "=" * 80)
    print("📊 クエリパターン1: 顧客IDのみでクエリ")
    print("=" * 80)
    print("条件: customer_id = '1A2B3C'")
    print("-" * 80)

    from boto3.dynamodb.conditions import Key

    response = table.query(
        IndexName="OrdersByStatusDateAmount",
        KeyConditionExpression=Key("customer_id").eq("1A2B3C"),
    )

    print(f"結果: {response['Count']} 件の注文が見つかりました\n")
    for item in response["Items"]:
        print(
            f"  📦 {item['order_id']}: {item['status']} | "
            f"{item['order_date']} | ¥{item['amount']}"
        )


def query_pattern_2_by_status(resource, table_name: str = "orders-table"):
    """
    クエリパターン2: 顧客ID + ステータスでクエリ

    KeyConditionExpression:
    - customer_id = '1A2B3C'
    - status = 'PENDING'
    """
    table = resource.Table(table_name)

    print("\n" + "=" * 80)
    print("📊 クエリパターン2: 顧客ID + ステータスでクエリ")
    print("=" * 80)
    print("条件: customer_id = '1A2B3C' AND status = 'PENDING'")
    print("-" * 80)

    from boto3.dynamodb.conditions import Key

    response = table.query(
        IndexName="OrdersByStatusDateAmount",
        KeyConditionExpression=(
            Key("customer_id").eq("1A2B3C") & Key("status").eq("PENDING")
        ),
    )

    print(f"結果: {response['Count']} 件のPENDING注文が見つかりました\n")
    for item in response["Items"]:
        print(
            f"  📦 {item['order_id']}: {item['status']} | "
            f"{item['order_date']} | ¥{item['amount']}"
        )


def query_pattern_3_by_status_and_date(resource, table_name: str = "orders-table"):
    """
    クエリパターン3: 顧客ID + ステータス + 注文日でクエリ

    KeyConditionExpression:
    - customer_id = '1A2B3C'
    - status = 'PENDING'
    - order_date = '2025-11-04'
    """
    table = resource.Table(table_name)

    print("\n" + "=" * 80)
    print("📊 クエリパターン3: 顧客ID + ステータス + 注文日でクエリ")
    print("=" * 80)
    print(
        "条件: customer_id = '1A2B3C' AND status = 'PENDING' AND order_date = '2025-11-04'"
    )
    print("-" * 80)

    from boto3.dynamodb.conditions import Key

    response = table.query(
        IndexName="OrdersByStatusDateAmount",
        KeyConditionExpression=(
            Key("customer_id").eq("1A2B3C")
            & Key("status").eq("PENDING")
            & Key("order_date").eq("2025-11-04")
        ),
    )

    print(f"結果: {response['Count']} 件の注文が見つかりました\n")
    for item in response["Items"]:
        print(
            f"  📦 {item['order_id']}: {item['status']} | "
            f"{item['order_date']} | ¥{item['amount']}"
        )


def query_pattern_4_with_amount_range(resource, table_name: str = "orders-table"):
    """
    クエリパターン4: 顧客ID + ステータス + 注文日 + 金額範囲でクエリ

    KeyConditionExpression:
    - customer_id = '1A2B3C'
    - status = 'PENDING'
    - order_date = '2025-11-04'
    - amount > 100 (範囲条件)

    注: 範囲条件は最後のソートキー属性でのみ使用可能
    """
    table = resource.Table(table_name)

    print("\n" + "=" * 80)
    print("📊 クエリパターン4: 顧客ID + ステータス + 注文日 + 金額範囲でクエリ")
    print("=" * 80)
    print(
        "条件: customer_id = '1A2B3C' AND status = 'PENDING' AND "
        "order_date = '2025-11-04' AND amount > 100"
    )
    print("-" * 80)

    from boto3.dynamodb.conditions import Key

    response = table.query(
        IndexName="OrdersByStatusDateAmount",
        KeyConditionExpression=(
            Key("customer_id").eq("1A2B3C")
            & Key("status").eq("PENDING")
            & Key("order_date").eq("2025-11-04")
            & Key("amount").gt(Decimal("100"))
        ),
    )

    print(f"結果: {response['Count']} 件の注文が見つかりました（金額 > ¥100）\n")
    for item in response["Items"]:
        print(
            f"  📦 {item['order_id']}: {item['status']} | "
            f"{item['order_date']} | ¥{item['amount']}"
        )


def query_pattern_5_date_range(resource, table_name: str = "orders-table"):
    """
    クエリパターン5: 顧客ID + ステータス + 注文日範囲でクエリ

    KeyConditionExpression:
    - customer_id = '1A2B3C'
    - status = 'PENDING'
    - order_date BETWEEN '2025-11-04' AND '2025-11-05'
    """
    table = resource.Table(table_name)

    print("\n" + "=" * 80)
    print("📊 クエリパターン5: 顧客ID + ステータス + 注文日範囲でクエリ")
    print("=" * 80)
    print(
        "条件: customer_id = '1A2B3C' AND status = 'PENDING' AND "
        "order_date BETWEEN '2025-11-04' AND '2025-11-05'"
    )
    print("-" * 80)

    from boto3.dynamodb.conditions import Key

    response = table.query(
        IndexName="OrdersByStatusDateAmount",
        KeyConditionExpression=(
            Key("customer_id").eq("1A2B3C")
            & Key("status").eq("PENDING")
            & Key("order_date").between("2025-11-04", "2025-11-05")
        ),
    )

    print(f"結果: {response['Count']} 件の注文が見つかりました\n")
    for item in response["Items"]:
        print(
            f"  📦 {item['order_id']}: {item['status']} | "
            f"{item['order_date']} | ¥{item['amount']}"
        )


def describe_table_and_gsi(client, table_name: str = "orders-table"):
    """テーブルとGSIの情報を表示"""
    print("\n" + "=" * 80)
    print("📋 テーブル情報")
    print("=" * 80)

    try:
        response = client.describe_table(TableName=table_name)
        table = response["Table"]

        print(f"\n🏷️  テーブル名: {table['TableName']}")
        print(f"📊 テーブルステータス: {table['TableStatus']}")
        print(f"🔢 アイテム数: {table.get('ItemCount', 0)}")

        print("\n🔑 ベーステーブルキー:")
        for key in table["KeySchema"]:
            attr_type = next(
                a["AttributeType"]
                for a in table["AttributeDefinitions"]
                if a["AttributeName"] == key["AttributeName"]
            )
            key_type = (
                "パーティションキー" if key["KeyType"] == "HASH" else "ソートキー"
            )
            print(f"   • {key['AttributeName']} ({attr_type}) - {key_type}")

        if "GlobalSecondaryIndexes" in table:
            print("\n🌐 グローバルセカンダリインデックス (GSI):")
            for gsi in table["GlobalSecondaryIndexes"]:
                print(f"\n   📇 インデックス名: {gsi['IndexName']}")
                print(f"   📊 ステータス: {gsi['IndexStatus']}")
                print("   🔑 キースキーマ:")
                for key in gsi["KeySchema"]:
                    attr_type = next(
                        a["AttributeType"]
                        for a in table["AttributeDefinitions"]
                        if a["AttributeName"] == key["AttributeName"]
                    )
                    key_type = (
                        "パーティションキー"
                        if key["KeyType"] == "HASH"
                        else "ソートキー"
                    )
                    print(f"      • {key['AttributeName']} ({attr_type}) - {key_type}")
                print(f"   🎯 プロジェクション: {gsi['Projection']['ProjectionType']}")

        print("\n" + "=" * 80)

    except ClientError as e:
        print(f"❌ エラー: {e}")


def cleanup_table(client, table_name: str = "orders-table"):
    """テーブルを削除（クリーンアップ用）"""
    try:
        print(f"\n🗑️  テーブル '{table_name}' を削除中...")
        client.delete_table(TableName=table_name)
        print(f"✅ テーブル '{table_name}' の削除を開始しました")
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            print(f"ℹ️  テーブル '{table_name}' は存在しません")
        else:
            print(f"❌ エラー: {e}")
        return False


def main():
    """メイン実行関数"""
    print("\n" + "=" * 80)
    print("🚀 DynamoDB マルチ属性複合キーのデモ")
    print("=" * 80)
    print("\nこのデモは、DynamoDBのGSIで最大8つの属性を使用する")
    print("マルチ属性複合キー機能を実証します。")
    print("\n参照: https://aws.amazon.com/jp/blogs/news/")
    print("      multi-key-support-for-global-secondary-index-in-amazon-dynamodb/")
    print("=" * 80)

    table_name = "orders-table"

    # クライアントとリソースを取得
    client = get_dynamodb_client()
    resource = get_dynamodb_resource()

    # テーブルを作成
    if not create_orders_table(client, table_name):
        print("❌ テーブル作成に失敗しました")
        return

    # テーブルとGSIの情報を表示
    describe_table_and_gsi(client, table_name)

    # サンプルデータを挿入
    insert_sample_data(resource, table_name)

    # 各種クエリパターンを実行
    query_pattern_1_all_for_customer(resource, table_name)
    query_pattern_2_by_status(resource, table_name)
    query_pattern_3_by_status_and_date(resource, table_name)
    query_pattern_4_with_amount_range(resource, table_name)
    query_pattern_5_date_range(resource, table_name)

    print("\n" + "=" * 80)
    print("✅ デモ完了！")
    print("=" * 80)
    print("\n💡 ヒント:")
    print("  • AWSプロファイルを指定する場合:")
    print("    export AWS_PROFILE=your-profile-name")
    print("  • テーブルをクリーンアップする場合:")
    print("    aws dynamodb delete-table --table-name orders-table")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
