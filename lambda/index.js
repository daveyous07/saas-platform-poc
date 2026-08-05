/**
 * Serverless Multi-Tenant Lambda Router
 * Extracts tenant_id from Cognito JWT and routes S3 requests
 */

const AWS = require('aws-sdk');

const s3 = new AWS.S3();
const S3_BUCKET_NAME = process.env.S3_BUCKET_NAME;
const ALLOWED_TENANTS = (process.env.ALLOWED_TENANTS || '').split(',').filter(t => t);

/**
 * Extract JWT token from Authorization header
 */
function extractToken(event) {
  const authHeader = event.headers?.Authorization || event.headers?.authorization;
  if (!authHeader) {
    throw new Error('Missing Authorization header');
  }

  const parts = authHeader.split(' ');
  if (parts.length !== 2 || parts[0] !== 'Bearer') {
    throw new Error('Invalid Authorization header format');
  }

  return parts[1];
}

/**
 * Decode JWT without verification (trusts Cognito)
 * In production, verify the JWT signature against Cognito's public keys
 */
function decodeJWT(token) {
  try {
    const parts = token.split('.');
    if (parts.length !== 3) {
      throw new Error('Invalid JWT format');
    }

    const payload = parts[1];
    const decoded = Buffer.from(payload, 'base64').toString('utf-8');
    return JSON.parse(decoded);
  } catch (error) {
    throw new Error(`JWT decode error: ${error.message}`);
  }
}

/**
 * Extract and validate tenant_id from JWT claims
 */
function extractTenantId(claims) {
  const tenantId = claims['custom:tenant_id'];

  if (!tenantId) {
    throw new Error('Missing custom:tenant_id in JWT claims');
  }

  // Validate tenant_id format (alphanumeric + hyphen)
  if (!/^[a-zA-Z0-9-]+$/.test(tenantId)) {
    throw new Error('Invalid tenant_id format');
  }

  // Validate against allowed tenants (optional, for POC flexibility)
  if (ALLOWED_TENANTS.length > 0 && !ALLOWED_TENANTS.includes(tenantId)) {
    throw new Error(`Tenant '${tenantId}' is not authorized`);
  }

  return tenantId;
}

/**
 * Route request to tenant-specific S3 path
 */
async function routeToTenant(tenantId, action, objectKey) {
  const s3Key = `${tenantId}/${objectKey || 'index.json'}`;

  try {
    if (action === 'GET') {
      const response = await s3.getObject({
        Bucket: S3_BUCKET_NAME,
        Key: s3Key
      }).promise();

      return {
        statusCode: 200,
        body: response.Body.toString('utf-8'),
        headers: {
          'Content-Type': response.ContentType || 'application/json'
        }
      };
    } else if (action === 'PUT') {
      await s3.putObject({
        Bucket: S3_BUCKET_NAME,
        Key: s3Key,
        Body: objectKey || '{}',
        ContentType: 'application/json'
      }).promise();

      return {
        statusCode: 201,
        body: JSON.stringify({ message: `Object created at ${s3Key}` }),
        headers: { 'Content-Type': 'application/json' }
      };
    } else if (action === 'LIST') {
      const response = await s3.listObjectsV2({
        Bucket: S3_BUCKET_NAME,
        Prefix: `${tenantId}/`,
        Delimiter: '/'
      }).promise();

      return {
        statusCode: 200,
        body: JSON.stringify({
          tenant: tenantId,
          objects: response.Contents || [],
          prefixes: response.CommonPrefixes || []
        }),
        headers: { 'Content-Type': 'application/json' }
      };
    } else {
      throw new Error(`Unsupported action: ${action}`);
    }
  } catch (error) {
    throw new Error(`S3 operation failed: ${error.message}`);
  }
}

/**
 * Lambda Handler
 */
exports.handler = async (event) => {
  console.log('Received event:', JSON.stringify(event, null, 2));

  try {
    // Step 1: Extract JWT token
    const token = extractToken(event);

    // Step 2: Decode JWT (extract claims)
    const claims = decodeJWT(token);
    console.log('JWT Claims:', { sub: claims.sub, email: claims.email, tenantId: claims['custom:tenant_id'] });

    // Step 3: Extract and validate tenant_id
    const tenantId = extractTenantId(claims);
    console.log(`Tenant ID validated: ${tenantId}`);

    // Step 4: Extract action and object key from request
    const httpMethod = event.httpMethod || 'GET';
    const path = event.path || event.rawPath || '/';
    const objectKey = path.replace(/^\//, '').replace(/\/$/, '') || '';

    // Step 5: Route to tenant-specific S3 path
    console.log(`Routing ${httpMethod} request to tenant '${tenantId}', key: '${objectKey}'`);
    const response = await routeToTenant(tenantId, httpMethod, objectKey);

    return response;
  } catch (error) {
    console.error('Error:', error);
    return {
      statusCode: error.message.includes('Missing') || error.message.includes('Invalid') ? 400 : 403,
      body: JSON.stringify({
        error: 'Unauthorized',
        message: error.message
      }),
      headers: { 'Content-Type': 'application/json' }
    };
  }
};
