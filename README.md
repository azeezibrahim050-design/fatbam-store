# Fatbam Store

Django marketplace starter with customer, vendor, and marketplace-admin workflows.

## Local development

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The local configuration uses SQLite and serves uploaded media only while
`DJANGO_DEBUG` is enabled. Public registration supports customer and vendor
accounts; administrator access is granted through Django staff/superuser
permissions, never through the public registration form.

## Marketplace roles

- **Customer:** browse public products, manage a cart, place orders, and see
  their own order history.
- **Vendor:** apply for an account, then manage only their own products and see
  only order lines containing their products. New vendors cannot list products
  until approved by an administrator.
- **Administrator:** use Django staff permissions to manage users, vendor
  approvals, all products and images, and all orders.

Orders preserve product prices at purchase time and reduce stock in a database
transaction. Vendor order views omit other sellers' line items and customer
delivery addresses.

## Product photos

Vendors can upload up to 8 JPEG, PNG, or WebP images per product (5 MB each).
Uploads are validated with Pillow, normalized for orientation, resized to at
most 2000×2000, and stored as optimized WebP files. Product images can be
removed individually; hiding a product preserves its order history.
Products without vendor photos use locally bundled food and market photography.
Image sources, photographers, and license details are listed in
`static/images/products/credits.txt`.

## Deployment configuration

Set `DJANGO_DEBUG=False`, a unique `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
and `DJANGO_CSRF_TRUSTED_ORIGINS` in the deployment environment. HTTPS redirect,
secure session/CSRF cookies, and HSTS are enabled when debug mode is disabled.
Local development defaults to SQLite; set `DJANGO_DB_ENGINE=postgresql` and
provide `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_HOST`
to use PostgreSQL. `POSTGRES_PORT` defaults to `5432`. For local or
single-instance SQLite deployments, `DJANGO_DB_NAME` selects the database file.
Docker images collect static files during build and automatically apply
migrations whenever the container starts.

Before accepting real customer payments, configure a production database and
persistent media storage, connect a payment provider, and define
shipping, tax, refund, and order-fulfilment policies. Payment processing and
automated fulfilment are intentionally not configured in this project yet.
Checkout is disabled by default when `DJANGO_DEBUG=False`; do not enable
`DJANGO_CHECKOUT_ENABLED` until a payment provider or an explicit offline
payment workflow is configured.

### Docker

Build and run the production image with Docker. Provide the required Django
and PostgreSQL settings through a deployment environment file (do not bake
secrets into the image). The PostgreSQL host must be reachable from the
container, such as on the same Docker network. Keep uploaded media on a
persistent, writable volume:

```sh
docker build -t fatbam-store .
docker run --rm -p 8000:8000 --env-file .env \
  -v fatbam-media:/app/media \
  fatbam-store
```

The `.env` file should set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
`DJANGO_CSRF_TRUSTED_ORIGINS`, `POSTGRES_DB`, `POSTGRES_USER`,
`POSTGRES_PASSWORD`, and `POSTGRES_HOST`. The image runs migrations before
starting Gunicorn and serves collected static files with WhiteNoise.
