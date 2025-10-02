import json
import boto3
import os
from typing import Dict, List, Any

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Manage icons - supports bulk operations for seeding data
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        action = body.get('action')
        
        if action == 'seed':
            return seed_icons(body.get('icons', []))
        elif action == 'update':
            return update_icon(body.get('type'), body.get('name'), body.get('icon'))
        elif action == 'delete':
            return delete_icon(body.get('type'), body.get('name'))
        else:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Invalid action. Supported: seed, update, delete'})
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

def seed_icons(icons: List[Dict[str, str]]) -> Dict[str, Any]:
    """Seed the database with initial icon data"""
    try:
        with table.batch_writer() as batch:
            for icon in icons:
                batch.put_item(Item={
                    'type': icon['type'],
                    'name': icon['name'],
                    'icon': icon['icon']
                })
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'message': f'Successfully seeded {len(icons)} icons'})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Failed to seed icons: {str(e)}'})
        }

def update_icon(icon_type: str, name: str, icon: str) -> Dict[str, Any]:
    """Update a single icon"""
    try:
        table.put_item(Item={
            'type': icon_type,
            'name': name,
            'icon': icon
        })
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'message': 'Icon updated successfully'})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Failed to update icon: {str(e)}'})
        }

def delete_icon(icon_type: str, name: str) -> Dict[str, Any]:
    """Delete a single icon"""
    try:
        table.delete_item(Key={
            'type': icon_type,
            'name': name
        })
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'message': 'Icon deleted successfully'})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Failed to delete icon: {str(e)}'})
        }
