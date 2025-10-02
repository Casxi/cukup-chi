# FridgeWiz AWS Icon Service

This directory contains the AWS infrastructure and code for the FridgeWiz icon service, which provides dynamic, database-driven icons for categories and areas.

## Architecture

- **DynamoDB**: Stores icon mappings with `type` (categories/areas) and `name` as composite key
- **Lambda Functions**: Handle icon retrieval and management
- **API Gateway**: Exposes REST API for icon operations
- **Terraform**: Infrastructure as Code for easy deployment

## Features

- ✅ **Dynamic Icons**: Icons stored in database, not hardcoded
- ✅ **Comprehensive Coverage**: 80+ cuisines and 20+ categories with appropriate icons
- ✅ **Fallback System**: Graceful degradation if AWS service is unavailable
- ✅ **Easy Management**: REST API for adding/updating icons
- ✅ **Scalable**: Pay-per-request DynamoDB, serverless Lambda

## Deployment

### Prerequisites

1. AWS CLI configured with appropriate permissions
2. Terraform installed
3. Python 3.9+ for Lambda functions

### Quick Deploy

```bash
# Deploy everything
./deploy.sh

# The script will output the API Gateway URL
# Set this as ICON_SERVICE_URL in your backend environment
```

### Manual Deployment

```bash
# 1. Deploy infrastructure
cd terraform
terraform init
terraform plan
terraform apply

# 2. Deploy Lambda functions
cd ../lambda
zip get_icons.zip get_icons.py
aws lambda update-function-code --function-name fridgewiz-get-icons --zip-file fileb://get_icons.zip

zip manage_icons.zip manage_icons.py
aws lambda update-function-code --function-name fridgewiz-manage-icons --zip-file fileb://manage_icons.zip

# 3. Seed the database
cd ../data
python3 seed_icons.py <API_GATEWAY_URL>
```

## API Endpoints

### Get Icons
```
GET /icons/{type}
```
Returns all icons for a specific type (categories or areas).

**Response:**
```json
{
  "type": "categories",
  "icons": [
    {"name": "Beef", "icon": "🥩"},
    {"name": "Chicken", "icon": "🍗"}
  ]
}
```

### Manage Icons
```
POST /icons
```

**Update Icon:**
```json
{
  "action": "update",
  "type": "categories",
  "name": "Beef",
  "icon": "🥩"
}
```

**Delete Icon:**
```json
{
  "action": "delete",
  "type": "categories",
  "name": "Beef"
}
```

**Seed Icons (Bulk):**
```json
{
  "action": "seed",
  "icons": [
    {"type": "categories", "name": "Beef", "icon": "🥩"},
    {"type": "areas", "name": "Turkish", "icon": "🥙"}
  ]
}
```

## Environment Variables

Set these in your backend environment:

```bash
ICON_SERVICE_URL=https://your-api-gateway-url.execute-api.us-east-1.amazonaws.com/prod
```

## Icon Coverage

### Categories (20+)
- Beef, Chicken, Pork, Lamb, Goat, Seafood
- Vegetarian, Vegan, Dessert, Breakfast
- Pasta, Soup, Salad, Snack, Side
- Starter, Sauce, Bread, Beverage

### Areas/Cuisines (80+)
- **Asian**: Chinese, Japanese, Thai, Vietnamese, Korean, Indian, Pakistani, etc.
- **European**: Italian, French, German, Spanish, British, Greek, Turkish, etc.
- **American**: American, Canadian, Mexican, Brazilian, Argentinian, etc.
- **Middle Eastern**: Lebanese, Israeli, Iranian, Turkish, etc.
- **African**: Moroccan, Ethiopian, Egyptian, South African, etc.

## Cost Estimation

- **DynamoDB**: ~$0.25 per million requests (very low for this use case)
- **Lambda**: ~$0.20 per million requests
- **API Gateway**: ~$3.50 per million requests
- **Total**: ~$4 per million requests (practically free for most applications)

## Troubleshooting

### Icons not loading
1. Check if `ICON_SERVICE_URL` is set correctly
2. Verify API Gateway is deployed and accessible
3. Check Lambda function logs in CloudWatch
4. Backend will fallback to hardcoded icons if AWS service fails

### Adding new icons
```bash
# Update the seed_icons.py file with new icons
# Then re-run the seeding script
python3 seed_icons.py <API_GATEWAY_URL>
```

### Updating existing icons
```bash
curl -X POST <API_GATEWAY_URL>/icons \
  -H "Content-Type: application/json" \
  -d '{"action": "update", "type": "categories", "name": "Beef", "icon": "🥩"}'
```
