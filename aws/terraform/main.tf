terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region  = "us-west-2"
  profile = "admin-lite"
}

# DynamoDB table for icon storage
resource "aws_dynamodb_table" "icons" {
  name           = "fridgewiz-icons"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "type"
  range_key      = "name"

  attribute {
    name = "type"
    type = "S"
  }

  attribute {
    name = "name"
    type = "S"
  }

  tags = {
    Name        = "FridgeWiz Icons"
    Environment = "production"
  }
}

# IAM role for Lambda functions
resource "aws_iam_role" "lambda_role" {
  name = "fridgewiz-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

# IAM policy for DynamoDB access
resource "aws_iam_policy" "dynamodb_policy" {
  name        = "fridgewiz-dynamodb-policy"
  description = "Policy for DynamoDB access"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:BatchWriteItem",
          "dynamodb:BatchGetItem"
        ]
        Resource = [
          aws_dynamodb_table.icons.arn,
          "${aws_dynamodb_table.icons.arn}/index/*"
        ]
      }
    ]
  })
}

# Attach policies to role
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "lambda_dynamodb" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = aws_iam_policy.dynamodb_policy.arn
}

# Lambda function for getting icons
resource "aws_lambda_function" "get_icons" {
  filename         = "get_icons.zip"
  function_name    = "fridgewiz-get-icons"
  role            = aws_iam_role.lambda_role.arn
  handler         = "get_icons.lambda_handler"
  runtime         = "python3.9"
  timeout         = 30

  environment {
    variables = {
      TABLE_NAME = aws_dynamodb_table.icons.name
    }
  }
}

# Lambda function for managing icons
resource "aws_lambda_function" "manage_icons" {
  filename         = "manage_icons.zip"
  function_name    = "fridgewiz-manage-icons"
  role            = aws_iam_role.lambda_role.arn
  handler         = "manage_icons.lambda_handler"
  runtime         = "python3.9"
  timeout         = 30

  environment {
    variables = {
      TABLE_NAME = aws_dynamodb_table.icons.name
    }
  }
}

# API Gateway for icon service
resource "aws_api_gateway_rest_api" "icon_api" {
  name        = "fridgewiz-icon-api"
  description = "API for FridgeWiz icon management"
}

# API Gateway resources
resource "aws_api_gateway_resource" "icons" {
  rest_api_id = aws_api_gateway_rest_api.icon_api.id
  parent_id   = aws_api_gateway_rest_api.icon_api.root_resource_id
  path_part   = "icons"
}

resource "aws_api_gateway_resource" "icons_type" {
  rest_api_id = aws_api_gateway_rest_api.icon_api.id
  parent_id   = aws_api_gateway_resource.icons.id
  path_part   = "{type}"
}

# GET /icons/{type}
resource "aws_api_gateway_method" "get_icons" {
  rest_api_id   = aws_api_gateway_rest_api.icon_api.id
  resource_id   = aws_api_gateway_resource.icons_type.id
  http_method   = "GET"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "get_icons" {
  rest_api_id = aws_api_gateway_rest_api.icon_api.id
  resource_id = aws_api_gateway_resource.icons_type.id
  http_method = aws_api_gateway_method.get_icons.http_method

  integration_http_method = "POST"
  type                   = "AWS_PROXY"
  uri                    = aws_lambda_function.get_icons.invoke_arn
}

# POST /icons
resource "aws_api_gateway_method" "manage_icons" {
  rest_api_id   = aws_api_gateway_rest_api.icon_api.id
  resource_id   = aws_api_gateway_resource.icons.id
  http_method   = "POST"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "manage_icons" {
  rest_api_id = aws_api_gateway_rest_api.icon_api.id
  resource_id = aws_api_gateway_resource.icons.id
  http_method = aws_api_gateway_method.manage_icons.http_method

  integration_http_method = "POST"
  type                   = "AWS_PROXY"
  uri                    = aws_lambda_function.manage_icons.invoke_arn
}

# Lambda permissions
resource "aws_lambda_permission" "api_gateway_get_icons" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.get_icons.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.icon_api.execution_arn}/*/*"
}

resource "aws_lambda_permission" "api_gateway_manage_icons" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.manage_icons.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.icon_api.execution_arn}/*/*"
}

# Deploy API
resource "aws_api_gateway_deployment" "icon_api_deployment" {
  depends_on = [
    aws_api_gateway_integration.get_icons,
    aws_api_gateway_integration.manage_icons,
  ]

  rest_api_id = aws_api_gateway_rest_api.icon_api.id
  stage_name  = "prod"
}

# Output the API Gateway URL
output "api_gateway_url" {
  value = aws_api_gateway_deployment.icon_api_deployment.invoke_url
}
