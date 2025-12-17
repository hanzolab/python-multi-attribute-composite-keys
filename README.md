# DynamoDB Multi-Attribute Composite Key Demo

This project demonstrates the implementation of a multi-attribute composite key
for a Global Secondary Index (GSI) in Amazon DynamoDB using boto3.

It ports content introduced in an official AWS blog post to Python (boto3)
and provides fully working sample code.

## 📖 Overview

DynamoDB Global Secondary Indexes (GSIs) now support up to eight attributes:
- **Up to four partition key attributes**
- **Up to four sort key attributes**

This eliminates the need for traditional workarounds such as concatenating attributes into a single string, allowing each attribute to retain its native data type (String, Number, or Binary).

## 🔗 Reference

Official AWS blog post：
- [Multi-key support for Global Secondary Index in Amazon DynamoDB](https://aws.amazon.com/jp/blogs/database/multi-key-support-for-global-secondary-index-in-amazon-dynamodb/)

## 🏗️ Architecture

### Base Table: `orders-table`
- **PK**: `order_id` (String)

### Global Secondary Index: `OrdersByStatusDateAmount`
- **PK**: `customer_id` (String)
- **SK1**: `status` (String) - equality condition
- **SK2**: `order_date` (String) - equality condition
- **SK3**: `amount` (Number) - range condition supported

## 📋 Requirements

- uv
- Python 3.13+
- boto3 1.42.11+
- AWS Account

## 🚀 Setup

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure AWS credential

```bash
# Configure the AWS Profile
export AWS_PROFILE=<YOUR PROFILE NAME>
```

## 🎯 Run

```bash
uv run python main.py
```

## 📊 Implemented Query Patterns

This demo implements 5 query patterns:

### Pattern 1: Retrieve all orders for customer
```python
customer_id = "1A2B3C"
```
**Result**: All orders for the specified customer

### Pattern 2: Filter by status
```python
customer_id = "1A2B3C" AND status = "PENDING"
```
**Result**: Orders in the PENDING status for the specified customer

### Pattern 3: Filter by status and order data
```python
customer_id = "1A2B3C" AND status = "PENDING" AND order_date = "2025-11-04"
```
**Result**: PENDING orders on the specified date

### Pattern 4: Filter by amount range
```python
customer_id = "1A2B3C" AND 
status = "PENDING" AND 
order_date = "2025-11-04" AND 
amount > 100
```
**Result**: Orders with an amount greater than 100

### Pattern 5: Filter by date range
```python
customer_id = "1A2B3C" AND 
status = "PENDING" AND 
order_date BETWEEN "2025-11-04" AND "2025-11-05"
```
**Result**: PENDING orders within the specified date range

## 🔑 Important Constraints

### Query Constraints

1. Partition Key Requirements
    - An equality condition (`=`) is required for all partition key attributes

2. Sort Key Order
    - Sort keys must be specified from left to right (skipping is not allowed)
    - ✅ Valid: SK1 only, SK1 + SK2, SK1 + SK2 + SK3
    - ❌ Invalid: SK1 + SK3 (SK2 is skipped)

3. Range Condition Restrictions
    - Range conditions (`<`, `>`, `<=`, `>=`, `BETWEEN`, `BEGINS_WITH`) can be applied only to the last sort key attribute
    - ✅ Valid: `SK1 = X AND SK2 = Y AND SK3 > Z`
    - ❌ Invalid: `SK1 > X AND SK2 = Y`

## 💡 Key Features

### Native Data Type Support

- Each attribute retains its native data type (String, Number, Binary)
- No workaround using string concatenation is required

### Efficient Queries

- Direct queries using combinations of multiple attributes
- No data reshaping or reconstruction is necessary

### Simple Sharding

- Multiple partition keys help reduce the risk of hot partitions
- Throughput can be increased by up to 5× (depending on the number of distinct status values)

### Sparse Index

- Preserves the sparsity of the GSI
- Items missing key attributes are not indexed
- Effective for cost optimization

## 📁 Project Structure

```
.
├── main.py           # Main demo script
├── pyproject.toml    # Project configuration and dependencies
└── README.md         # This file
```

## 🔧 Key Implementation Functions

| Function Name | Description |
|--------|------|
| `create_orders_table()` | Creates a table with a multi-attribute composite key |
| `insert_sample_data()` | Inserts sample order data |
| `query_pattern_1_all_for_customer()` | Queries by customer ID only |
| `query_pattern_2_by_status()` | Queries by customer ID and status |
| `query_pattern_3_by_status_and_date()` | Queries by customer ID, status, and date |
| `query_pattern_4_with_amount_range()` | Filters by an amount range |
| `query_pattern_5_date_range()` | Filters by a date range |
| `describe_table_and_gsi()` | Displays table and GSI information |

## 🎨 Example Code

### Create the table

> [!NOTE]
> This example uses the new multi-attribute key support for GSIs,
> which allows multiple partition and sort key attributes.

```python
response = client.create_table(
    TableName='orders-table',
    AttributeDefinitions=[
        {'AttributeName': 'order_id', 'AttributeType': 'S'},
        {'AttributeName': 'customer_id', 'AttributeType': 'S'},
        {'AttributeName': 'status', 'AttributeType': 'S'},
        {'AttributeName': 'order_date', 'AttributeType': 'S'},
        {'AttributeName': 'amount', 'AttributeType': 'N'},
    ],
    KeySchema=[
        {'AttributeName': 'order_id', 'KeyType': 'HASH'}
    ],
    GlobalSecondaryIndexes=[
        {
            'IndexName': 'OrdersByStatusDateAmount',
            'KeySchema': [
                {'AttributeName': 'customer_id', 'KeyType': 'HASH'},
                {'AttributeName': 'status', 'KeyType': 'RANGE'},
                {'AttributeName': 'order_date', 'KeyType': 'RANGE'},
                {'AttributeName': 'amount', 'KeyType': 'RANGE'},
            ],
            'Projection': {'ProjectionType': 'ALL'},
            'ProvisionedThroughput': {
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5,
            },
        }
    ],
    # ...
)
```

### Run Query

```python
from boto3.dynamodb.conditions import Key

response = table.query(
    IndexName='OrdersByStatusDateAmount',
    KeyConditionExpression=(
        Key('customer_id').eq('1A2B3C') &
        Key('status').eq('PENDING') &
        Key('order_date').eq('2025-11-04') &
        Key('amount').gt(100)
    )
)
```

## 🧹 Cleanup

### Delete the table

```bash
# Using the AWS CLI
aws dynamodb delete-table --table-name orders-table --profile <YOUR PROFILE NAME>
```

## 📚 Other resources

- [Using Global Secondary Indexes in DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html)
- [boto3 DynamoDB Reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/dynamodb.html)
- [Best practices for designing and architecting with DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [Query API Reference](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.html)

## 📝 License

MIT License. See [LICENSE](LICENSE) for details.


## 🤝 Contributing
Pull requests and issues are welcome.

This repository is a personal learning project.
Small improvements, fixes, and additional examples are appreciated.

Please note:
- The `main` branch is protected
- Force pushes to `main` are not allowed
- All pull requests are reviewed and merged by the repository owner

---

> [!CAUTION]
> This demo may incur AWS charges.
> Please make sure to clean up all resources after testing.
