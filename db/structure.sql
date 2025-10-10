CREATE TABLE IF NOT EXISTS "schema_migrations" ("version" varchar NOT NULL PRIMARY KEY);
CREATE TABLE IF NOT EXISTS "ar_internal_metadata" ("key" varchar NOT NULL PRIMARY KEY, "value" varchar, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL);
CREATE TABLE IF NOT EXISTS "users" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "email" varchar DEFAULT '' NOT NULL, "encrypted_password" varchar DEFAULT '' NOT NULL, "reset_password_token" varchar, "reset_password_sent_at" datetime(6), "remember_created_at" datetime(6), "sign_in_count" integer DEFAULT 0 NOT NULL, "current_sign_in_at" datetime(6), "last_sign_in_at" datetime(6), "current_sign_in_ip" varchar, "last_sign_in_ip" varchar, "failed_attempts" integer DEFAULT 0 NOT NULL, "unlock_token" varchar, "locked_at" datetime(6), "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, "discarded_at" datetime(6) /*application='BlenderRenderFarm'*/);
CREATE UNIQUE INDEX "index_users_on_email" ON "users" ("email") /*application='BlenderRenderFarm'*/;
CREATE UNIQUE INDEX "index_users_on_reset_password_token" ON "users" ("reset_password_token") /*application='BlenderRenderFarm'*/;
CREATE UNIQUE INDEX "index_users_on_unlock_token" ON "users" ("unlock_token") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "active_storage_blobs" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "key" varchar NOT NULL, "filename" varchar NOT NULL, "content_type" varchar, "metadata" text, "service_name" varchar NOT NULL, "byte_size" bigint NOT NULL, "checksum" varchar, "created_at" datetime(6) NOT NULL);
CREATE UNIQUE INDEX "index_active_storage_blobs_on_key" ON "active_storage_blobs" ("key") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "active_storage_attachments" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "name" varchar NOT NULL, "record_type" varchar NOT NULL, "record_id" bigint NOT NULL, "blob_id" bigint NOT NULL, "created_at" datetime(6) NOT NULL, CONSTRAINT "fk_rails_c3b3935057"
FOREIGN KEY ("blob_id")
  REFERENCES "active_storage_blobs" ("id")
);
CREATE INDEX "index_active_storage_attachments_on_blob_id" ON "active_storage_attachments" ("blob_id") /*application='BlenderRenderFarm'*/;
CREATE UNIQUE INDEX "index_active_storage_attachments_uniqueness" ON "active_storage_attachments" ("record_type", "record_id", "name", "blob_id") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "active_storage_variant_records" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "blob_id" bigint NOT NULL, "variation_digest" varchar NOT NULL, CONSTRAINT "fk_rails_993965df05"
FOREIGN KEY ("blob_id")
  REFERENCES "active_storage_blobs" ("id")
);
CREATE UNIQUE INDEX "index_active_storage_variant_records_uniqueness" ON "active_storage_variant_records" ("blob_id", "variation_digest") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "projects" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "name" varchar NOT NULL, "description" text, "user_id" varchar NOT NULL, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, "discarded_at" datetime(6) /*application='BlenderRenderFarm'*/, CONSTRAINT "fk_rails_b872a6760a"
FOREIGN KEY ("user_id")
  REFERENCES "users" ("id")
);
CREATE INDEX "index_projects_on_user_id" ON "projects" ("user_id") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "ec2_platforms" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "allocation_strategy" varchar DEFAULT 'BEST_FIT' NOT NULL, "minv_cpus" integer DEFAULT 0 NOT NULL, "maxv_cpus" integer DEFAULT 4 NOT NULL, "instance_types" text DEFAULT '[]' NOT NULL, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL);
CREATE TABLE IF NOT EXISTS "fargate_platforms" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "maxv_cpus" integer DEFAULT 4 NOT NULL, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL);
CREATE TABLE IF NOT EXISTS "job_definitions" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "name" varchar NOT NULL, "image" varchar DEFAULT 'ubuntu:latest' NOT NULL, "command" varchar NOT NULL, "environment" varchar DEFAULT '{}' NOT NULL, "required_memory" integer DEFAULT 1024 NOT NULL, "required_cpus" integer DEFAULT 1 NOT NULL, "required_gpus" integer, "revision" integer, "arn" varchar, "infrastructure_status" integer DEFAULT 0 NOT NULL, "infrastructure_status_message" text, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, "discarded_at" datetime(6) /*application='BlenderRenderFarm'*/);
CREATE INDEX "index_job_definitions_on_infrastructure_status" ON "job_definitions" ("infrastructure_status") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "job_queues" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "name" varchar NOT NULL, "priority" integer DEFAULT 1 NOT NULL, "state" varchar DEFAULT 'ENABLED' NOT NULL, "arn" varchar, "infrastructure_status" integer DEFAULT 0 NOT NULL, "infrastructure_status_message" text, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, "discarded_at" datetime(6) /*application='BlenderRenderFarm'*/);
CREATE TABLE IF NOT EXISTS "compute_environment_job_queues" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "compute_environment_id" integer NOT NULL, "job_queue_id" integer NOT NULL, "order" integer DEFAULT 1 NOT NULL, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, CONSTRAINT "fk_rails_dee8e98095"
FOREIGN KEY ("compute_environment_id")
  REFERENCES "compute_environments" ("id")
, CONSTRAINT "fk_rails_02cb2cdea8"
FOREIGN KEY ("job_queue_id")
  REFERENCES "job_queues" ("id")
);
CREATE INDEX "index_compute_environment_job_queues_on_compute_environment_id" ON "compute_environment_job_queues" ("compute_environment_id") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_compute_environment_job_queues_on_job_queue_id" ON "compute_environment_job_queues" ("job_queue_id") /*application='BlenderRenderFarm'*/;
CREATE UNIQUE INDEX "index_compute_env_job_queues" ON "compute_environment_job_queues" ("compute_environment_id", "job_queue_id") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_job_definitions_on_discarded_at" ON "job_definitions" ("discarded_at") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_job_queues_on_discarded_at" ON "job_queues" ("discarded_at") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_projects_on_discarded_at" ON "projects" ("discarded_at") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_users_on_discarded_at" ON "users" ("discarded_at") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "compute_environments" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "name" varchar NOT NULL, "state" varchar DEFAULT 'ENABLED' NOT NULL, "arn" varchar, "infrastructure_status" integer DEFAULT 0 NOT NULL, "infrastructure_status_message" text, "platform_type" varchar NOT NULL, "platform_id" integer NOT NULL, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, "discarded_at" datetime(6), "compute_type" integer DEFAULT 0 NOT NULL /*application='BlenderRenderFarm'*/);
CREATE INDEX "index_compute_environments_on_platform" ON "compute_environments" ("platform_type", "platform_id") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_compute_environments_on_name" ON "compute_environments" ("name") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_compute_environments_on_state" ON "compute_environments" ("state") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_compute_environments_on_infrastructure_status" ON "compute_environments" ("infrastructure_status") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_compute_environments_on_discarded_at" ON "compute_environments" ("discarded_at") /*application='BlenderRenderFarm'*/;
CREATE TABLE IF NOT EXISTS "assets" ("id" integer PRIMARY KEY AUTOINCREMENT NOT NULL, "project_id" integer, "job_id" integer, "created_at" datetime(6) NOT NULL, "updated_at" datetime(6) NOT NULL, CONSTRAINT "fk_rails_482b1a75cc"
FOREIGN KEY ("project_id")
  REFERENCES "projects" ("id")
, CONSTRAINT "fk_rails_7ee1c9acb0"
FOREIGN KEY ("job_id")
  REFERENCES "jobs" ("id")
);
CREATE INDEX "index_assets_on_project_id" ON "assets" ("project_id") /*application='BlenderRenderFarm'*/;
CREATE INDEX "index_assets_on_job_id" ON "assets" ("job_id") /*application='BlenderRenderFarm'*/;
INSERT INTO "schema_migrations" (version) VALUES
('20250914035616'),
('20250502041026'),
('20250427064259'),
('20250331023938'),
('20250330225518'),
('20250330012330'),
('20250106022103'),
('20250106010819'),
('20250106004117');

