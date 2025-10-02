import json
import boto3
import os
from typing import Dict, List, Any

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Get icons for a specific type (categories or areas)
    """
    try:
        # Extract type from path parameters
        icon_type = event.get('pathParameters', {}).get('type')
        
        if not icon_type:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Type parameter is required'})
            }
        
        # Query DynamoDB for all icons of this type
        response = table.query(
            KeyConditionExpression='#type = :type',
            ExpressionAttributeNames={'#type': 'type'},
            ExpressionAttributeValues={':type': icon_type}
        )
        
        # Format the response
        icons = []
        for item in response['Items']:
            icons.append({
                'name': item['name'],
                'icon': item['icon']
            })
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'type': icon_type,
                'icons': icons
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': 'Internal server error'})
        }
