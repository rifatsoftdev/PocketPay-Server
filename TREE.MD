rifatsoftdev@fedora-linux:~/Projects/PocketPay-Server$ tree
.
├── admin
│   ├── enums
│   │   ├── admin_enum.py
│   │   └── __init__.py
│   ├── router
│   │   ├── access_router.py
│   │   └── auth_router.py
│   ├── schema
│   │   ├── admin_schema.py
│   │   └── __init__.py
│   └── utils
│       └── get_current_admin.py
├── app
│   ├── core
│   │   ├── otp
│   │   │   ├── exceptions.py
│   │   │   ├── __init__.py
│   │   │   └── manager.py
│   ├── router
│   │   ├── admin_bill_provider_router.py
│   │   ├── admin_country_router.py
│   │   ├── admin_education_router.py
│   │   ├── agent_router.py
│   │   ├── auth_router.py
│   │   ├── bank_router.py
│   │   ├── bill_provider_router.py
│   │   ├── bill_router.py
│   │   ├── country_router.py
│   │   ├── dev_router.py
│   │   ├── donation_router.py
│   │   ├── education_router.py
│   │   ├── history_router.py
│   │   ├── merchant_router.py
│   │   ├── offer_router.py
│   │   ├── qr_router.py
│   │   ├── recharge_router.py
│   │   ├── settings_router.py
│   │   ├── template_router.py
│   │   ├── tfa_router.py
│   │   ├── transaction_fee_router.py
│   │   ├── user_router.py
│   │   ├── wallet_router.py
│   │   └── websocket_router.py
│   ├── schema
│   │   ├── auth_schemas.py
│   │   ├── bank_schema.py
│   │   ├── bill_schemas.py
│   │   ├── country_schema.py
│   │   ├── dev_schema.py
│   │   ├── donations_schema.py
│   │   ├── education_schema.py
│   │   ├── global_schema.py
│   │   ├── history_schema.py
│   │   ├── __init__.py
│   │   ├── notify_schema.py
│   │   ├── offer_schema.py
│   │   ├── otp_schema.py
│   │   ├── profile_schemas.py
│   │   ├── qr_schema.py
│   │   ├── recharge_schemas.py
│   │   ├── session_schema.py
│   │   ├── settings_schema.py
│   │   ├── tfa_schema.py
│   │   ├── user_schemas.py
│   │   └── wallet_schema.py
│   ├── services
│   │   ├── account
│   │   │   ├── account_service.py
│   │   │   ├── agentprofile_service.py
│   │   │   ├── billproviderprofile_service.py
│   │   │   ├── merchantprofile_service.py
│   │   │   ├── session_service.py
│   │   │   ├── tfa_services.py
│   │   │   └── user_services.py
│   │   ├── admin
│   │   │   ├── access_services.py
│   │   │   ├── admin_services.py
│   │   │   ├── admin_verification.py
│   │   │   └── transaction_fee_services.py
│   │   ├── auth
│   │   │   ├── auth_settings.py
│   │   │   ├── login_service.py
│   │   │   ├── otp_service.py
│   │   │   ├── password_service.py
│   │   │   ├── registration_service.py
│   │   │   ├── token_service.py
│   │   │   ├── user_repository.py
│   │   │   └── user_verification.py
│   │   ├── bank
│   │   │   └── bank_service.py
│   │   ├── config
│   │   │   └── settings_services.py
│   │   ├── country
│   │   │   └── country_service.py
│   │   ├── dev
│   │   │   └── developer_services.py
│   │   ├── education
│   │   │   └── education_service.py
│   │   ├── history
│   │   │   └── history_services.py
│   │   ├── __init__.py
│   │   ├── oauth
│   │   │   └── google_oauth.py
│   │   ├── offer
│   │   │   └── offer_services.py
│   │   ├── qr
│   │   │   └── qr_card.py
│   │   ├── session
│   │   │   └── session_service.py
│   │   ├── settings
│   │   ├── setup
│   │   │   └── setup_services.py
│   │   ├── transaction
│   │   │   ├── engine.py
│   │   │   ├── ledger.py
│   │   │   ├── service_charge.py
│   │   │   ├── transaction_service.py
│   │   │   └── validator.py
│   │   ├── user
│   │   └── wallet
│   │       ├── bill_services.py
│   │       ├── donation_services.py
│   │       ├── recharge_services.py
│   │       └── wallet_service.py
├── automation
│   ├── beat_schedule.py
│   ├── celery_app.py
│   ├── __init__.py
│   ├── schedules
│   └── tasks
│       ├── birthday.py
│       ├── daily.py
│       ├── hourly.py
│       ├── __init__.py
│       ├── maintenance.py
│       ├── monthly.py
│       ├── notification.py
│       ├── pay_later.py
│       ├── session.py
│       └── transaction.py
├── docker-compose.yml
├── public
│   ├── PocketPay.png
│   ├── Screenshot_20260510_231104.png
│   ├── Screenshot_20260515_164059.png
│   ├── Screenshot_20260515_164237.png
│   ├── Screenshot_20260515_164346.png
│   ├── Screenshot_20260515_164427.png
│   ├── Screenshot_20260526_183828.png
│   ├── Screenshot_20260526_183858.png
│   ├── Screenshot_20260526_183920.png
│   ├── Screenshot_20260526_183941.png
│   ├── Screenshot_20260526_183959.png
│   ├── Screenshot_20260526_184027.png
│   └── Screenshot_20260526_184102.png
├── README.md
├── requirements.txt
├── setup.sh
├── static
│   ├── bootstrap-5.3.8-dist
│   │   ├── css
│   │   │   ├── bootstrap.css
│   │   │   ├── bootstrap.css.map
│   │   │   ├── bootstrap-grid.css
│   │   │   ├── bootstrap-grid.css.map
│   │   │   ├── bootstrap-grid.min.css
│   │   │   ├── bootstrap-grid.min.css.map
│   │   │   ├── bootstrap-grid.rtl.css
│   │   │   ├── bootstrap-grid.rtl.css.map
│   │   │   ├── bootstrap-grid.rtl.min.css
│   │   │   ├── bootstrap-grid.rtl.min.css.map
│   │   │   ├── bootstrap.min.css
│   │   │   ├── bootstrap.min.css.map
│   │   │   ├── bootstrap-reboot.css
│   │   │   ├── bootstrap-reboot.css.map
│   │   │   ├── bootstrap-reboot.min.css
│   │   │   ├── bootstrap-reboot.min.css.map
│   │   │   ├── bootstrap-reboot.rtl.css
│   │   │   ├── bootstrap-reboot.rtl.css.map
│   │   │   ├── bootstrap-reboot.rtl.min.css
│   │   │   ├── bootstrap-reboot.rtl.min.css.map
│   │   │   ├── bootstrap.rtl.css
│   │   │   ├── bootstrap.rtl.css.map
│   │   │   ├── bootstrap.rtl.min.css
│   │   │   ├── bootstrap.rtl.min.css.map
│   │   │   ├── bootstrap-utilities.css
│   │   │   ├── bootstrap-utilities.css.map
│   │   │   ├── bootstrap-utilities.min.css
│   │   │   ├── bootstrap-utilities.min.css.map
│   │   │   ├── bootstrap-utilities.rtl.css
│   │   │   ├── bootstrap-utilities.rtl.css.map
│   │   │   ├── bootstrap-utilities.rtl.min.css
│   │   │   └── bootstrap-utilities.rtl.min.css.map
│   │   └── js
│   │       ├── bootstrap.bundle.js
│   │       ├── bootstrap.bundle.js.map
│   │       ├── bootstrap.bundle.min.js
│   │       ├── bootstrap.bundle.min.js.map
│   │       ├── bootstrap.esm.js
│   │       ├── bootstrap.esm.js.map
│   │       ├── bootstrap.esm.min.js
│   │       ├── bootstrap.esm.min.js.map
│   │       ├── bootstrap.js
│   │       ├── bootstrap.js.map
│   │       ├── bootstrap.min.js
│   │       └── bootstrap.min.js.map
│   ├── css
│   │   └── styles.css
│   ├── favicon.ico
│   ├── image
│   │   ├── logo.png
│   │   └── pocketpay200x200.png
│   └── js
│       ├── auth.js
│       ├── dashboard.js
│       ├── mobile_operators.js
│       ├── offers.js
│       └── utils.js
├── templates
│   ├── 404.html
│   ├── 500.html
│   ├── admin_create.html
│   ├── admin_login.html
│   ├── base_admin.html
│   ├── bill_provider.html
│   ├── components
│   │   ├── admin_header.html
│   │   ├── admin_scripts.html
│   │   ├── base_admin.html
│   │   ├── sidebar.html
│   │   └── toast_container.html
│   ├── country_manage.html
│   ├── dashboard.html
│   ├── delete_account_requests.html
│   ├── donation_manager.html
│   ├── education_institutes.html
│   ├── expired.html
│   ├── kyc_requests.html
│   ├── mobile_operators.html
│   ├── offer_manage.html
│   ├── profile.html
│   ├── reset_password.html
│   ├── settings_manager.html
│   ├── sidebar.html
│   ├── terms_and_conditions.html
│   ├── transaction_fees.html
│   ├── transactions.html
│   ├── users.html
│   └── wallets.html
