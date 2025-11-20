#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Google Drive Client - File and folder browsing operations"""

import os
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
import pandas as pd
import io


SCOPES = [
    'https://spreadsheets.google.com/feeds',
    'https://www.googleapis.com/auth/drive.readonly',
    'https://www.googleapis.com/auth/drive.file'
]


def get_google_credentials():
    """Get Google API credentials from service account file"""
    creds_file = 'google_credentials.json'
    if not os.path.exists(creds_file):
        raise Exception(f'Google credentials file not found: {creds_file}')

    credentials = Credentials.from_service_account_file(creds_file, scopes=SCOPES)
    return credentials


def get_drive_service():
    """Initialize and return Google Drive API service"""
    credentials = get_google_credentials()
    service = build('drive', 'v3', credentials=credentials)
    return service


def get_sheets_client():
    """Initialize and return Google Sheets client"""
    credentials = get_google_credentials()
    client = gspread.authorize(credentials)
    return client


def list_folders(parent_folder_id=None):
    """
    List folders in Google Drive

    Args:
        parent_folder_id: ID of parent folder. If None, lists folders in root

    Returns:
        List of folder dicts with id, name, modified time
    """
    try:
        service = get_drive_service()

        # Build query
        if parent_folder_id:
            query = f"'{parent_folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
        else:
            query = "mimeType='application/vnd.google-apps.folder' and trashed=false"

        # Execute query
        results = service.files().list(
            q=query,
            pageSize=100,
            fields="files(id, name, modifiedTime)",
            orderBy="name"
        ).execute()

        folders = results.get('files', [])

        return [{
            'id': folder['id'],
            'name': folder['name'],
            'modified': folder.get('modifiedTime', '')
        } for folder in folders]

    except Exception as e:
        raise Exception(f'Error listing folders: {str(e)}')


def list_files(folder_id=None, file_types=None):
    """
    List CSV and Excel files in Google Drive folder

    Args:
        folder_id: ID of folder to list files from. If None, lists from root
        file_types: List of MIME types to filter. If None, uses default CSV/Excel types

    Returns:
        List of file dicts with id, name, mimeType, size, modified time
    """
    try:
        service = get_drive_service()

        # Default file types: CSV, Excel, Google Sheets
        if file_types is None:
            file_types = [
                'text/csv',
                'application/vnd.ms-excel',
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'application/vnd.google-apps.spreadsheet'
            ]

        # Build query
        mime_query = ' or '.join([f"mimeType='{t}'" for t in file_types])

        if folder_id:
            query = f"'{folder_id}' in parents and ({mime_query}) and trashed=false"
        else:
            query = f"({mime_query}) and trashed=false"

        # Execute query
        results = service.files().list(
            q=query,
            pageSize=100,
            fields="files(id, name, mimeType, size, modifiedTime, webViewLink)",
            orderBy="modifiedTime desc"
        ).execute()

        files = results.get('files', [])

        return [{
            'id': file['id'],
            'name': file['name'],
            'mimeType': file['mimeType'],
            'size': int(file.get('size', 0)) if file.get('size') else 0,
            'modified': file.get('modifiedTime', ''),
            'webViewLink': file.get('webViewLink', '')
        } for file in files]

    except Exception as e:
        raise Exception(f'Error listing files: {str(e)}')


def get_file_metadata(file_id):
    """
    Get metadata for a specific file

    Args:
        file_id: Google Drive file ID

    Returns:
        Dict with file metadata
    """
    try:
        service = get_drive_service()

        file = service.files().get(
            fileId=file_id,
            fields="id, name, mimeType, size, modifiedTime, webViewLink"
        ).execute()

        return {
            'id': file['id'],
            'name': file['name'],
            'mimeType': file['mimeType'],
            'size': int(file.get('size', 0)) if file.get('size') else 0,
            'modified': file.get('modifiedTime', ''),
            'webViewLink': file.get('webViewLink', '')
        }

    except Exception as e:
        raise Exception(f'Error getting file metadata: {str(e)}')


def get_file_as_dataframe(file_id):
    """
    Read Google Drive file (CSV, Excel, or Google Sheets) as pandas DataFrame

    Args:
        file_id: Google Drive file ID

    Returns:
        pandas DataFrame with file contents
    """
    try:
        service = get_drive_service()

        # Get file metadata
        file = service.files().get(fileId=file_id, fields='mimeType, name').execute()
        mime_type = file['mimeType']

        # Handle Google Sheets
        if mime_type == 'application/vnd.google-apps.spreadsheet':
            client = get_sheets_client()
            spreadsheet = client.open_by_key(file_id)
            worksheet = spreadsheet.get_worksheet(0)
            records = worksheet.get_all_records()
            df = pd.DataFrame(records)

        # Handle CSV
        elif mime_type == 'text/csv':
            request = service.files().get_media(fileId=file_id)
            content = request.execute()
            df = pd.read_csv(io.BytesIO(content))

        # Handle Excel
        elif mime_type in ['application/vnd.ms-excel',
                          'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']:
            request = service.files().get_media(fileId=file_id)
            content = request.execute()
            df = pd.read_excel(io.BytesIO(content))

        else:
            raise Exception(f'Unsupported file type: {mime_type}')

        return df

    except Exception as e:
        raise Exception(f'Error reading file: {str(e)}')


def get_sheet_url_from_file_id(file_id):
    """
    Get Google Sheets URL from file ID

    Args:
        file_id: Google Drive file ID

    Returns:
        Google Sheets URL
    """
    return f'https://docs.google.com/spreadsheets/d/{file_id}/edit'


def search_files(query_string, folder_id=None):
    """
    Search for files in Google Drive

    Args:
        query_string: Search query string
        folder_id: Optional folder ID to search within

    Returns:
        List of matching files
    """
    try:
        service = get_drive_service()

        # Build query
        query = f"name contains '{query_string}' and trashed=false"
        if folder_id:
            query = f"'{folder_id}' in parents and {query}"

        results = service.files().list(
            q=query,
            pageSize=50,
            fields="files(id, name, mimeType, modifiedTime, webViewLink)",
            orderBy="modifiedTime desc"
        ).execute()

        files = results.get('files', [])

        return [{
            'id': file['id'],
            'name': file['name'],
            'mimeType': file['mimeType'],
            'modified': file.get('modifiedTime', ''),
            'webViewLink': file.get('webViewLink', '')
        } for file in files]

    except Exception as e:
        raise Exception(f'Error searching files: {str(e)}')
