<?php
header('Content-Type: application/json');

echo json_encode([
    'status' => 'ok',
    'service' => 'php_service',
    'message' => 'PHP backend is running',
    'php_version' => phpversion(),
]);
