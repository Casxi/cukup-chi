#!/bin/bash

# Deploy AWS infrastructure for FridgeWiz icon service
set -e

echo "🚀 Deploying FridgeWiz AWS Icon Service..."

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if Terraform is installed
if ! command -v terraform &> /dev/null; then
    echo "❌ Terraform is not installed. Please install it first."
    exit 1
fi

# Navigate to terraform directory
cd "$(dirname "$0")/terraform"

# Initialize Terraform
echo "📦 Initializing Terraform..."
terraform init

# Plan the deployment
echo "📋 Planning deployment..."
terraform plan -out=tfplan

# Apply the plan
echo "🏗️  Applying infrastructure..."
terraform apply tfplan

# Get the API Gateway URL
API_URL=$(terraform output -raw api_gateway_url)
echo "✅ API Gateway URL: $API_URL"

# Package Lambda functions
echo "📦 Packaging Lambda functions..."
cd ../lambda

# Package get_icons function
zip get_icons.zip get_icons.py
aws lambda update-function-code \
    --function-name fridgewiz-get-icons \
    --zip-file fileb://get_icons.zip

# Package manage_icons function
zip manage_icons.zip manage_icons.py
aws lambda update-function-code \
    --function-name fridgewiz-manage-icons \
    --zip-file fileb://manage_icons.zip

# Clean up zip files
rm get_icons.zip manage_icons.zip

# Seed the database with icons
echo "🌱 Seeding database with icons..."
cd ../data
python3 seed_icons.py "$API_URL"

echo "✅ Deployment complete!"
echo "🔗 API Gateway URL: $API_URL"
echo "📚 API Endpoints:"
echo "  GET  $API_URL/icons/{type}     - Get icons for a type"
echo "  POST $API_URL/icons            - Manage icons"
