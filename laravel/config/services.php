<?php

return [
    // Se configura por separado en Worker y origen, nunca en el cliente.
    'origin_shared_secret' => env('ORIGIN_SHARED_SECRET'),

    /*
    |--------------------------------------------------------------------------
    | Third Party Services
    |--------------------------------------------------------------------------
    |
    | This file is for storing the credentials for third party services such
    | as Resend, Postmark, AWS, and more. This file provides the de facto
    | location for this type of information, allowing packages to have
    | a conventional file to locate the various service credentials.
    |
    */

    // Firebase Authentication: solo configuración pública de proyecto web. No se usan cuentas de servicio.
    'firebase' => [
        'project_id' => env('FIREBASE_PROJECT_ID'),
        // Registro público (alta propia con rol fijo `consulta`). Apagado por omisión: activarlo es una decisión de despliegue.
        'registro_publico' => filter_var(env('FIREBASE_REGISTRO_PUBLICO', false), FILTER_VALIDATE_BOOL),
        'certificados_url' => 'https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com',
        'web' => [
            'apiKey' => env('FIREBASE_API_KEY'),
            'authDomain' => env('FIREBASE_AUTH_DOMAIN'),
            'projectId' => env('FIREBASE_PROJECT_ID'),
            'appId' => env('FIREBASE_APP_ID'),
        ],
    ],

    'postmark' => [
        'key' => env('POSTMARK_API_KEY'),
    ],

    'resend' => [
        'key' => env('RESEND_API_KEY'),
    ],

    'ses' => [
        'key' => env('AWS_ACCESS_KEY_ID'),
        'secret' => env('AWS_SECRET_ACCESS_KEY'),
        'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    ],

    'slack' => [
        'notifications' => [
            'bot_user_oauth_token' => env('SLACK_BOT_USER_OAUTH_TOKEN'),
            'channel' => env('SLACK_BOT_USER_DEFAULT_CHANNEL'),
        ],
    ],

];
