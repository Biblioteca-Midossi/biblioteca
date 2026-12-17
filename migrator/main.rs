mod embedded {
    use refinery::embed_migrations;
    embed_migrations!("../dbinit");
}

use tokio_postgres::NoTls;

#[tokio::main(flavor = "current_thread")]
async fn main() {
    dotenvy::dotenv().ok();

    if let Err(err) = migrate().await {
        eprintln!("migration failed: {err}");
        if let Some(migration_err) = err.downcast_ref::<refinery::Error>()
            && let Some(report) = migration_err.report()
        {
            for migration in report.applied_migrations() {
                eprintln!("  applied before failure: {migration}");
            }
        }
        std::process::exit(1);
    }
}

async fn migrate() -> Result<(), Box<dyn std::error::Error>> {
    let database_url = std::env::var("DATABASE_URL").map_err(|_| {
        std::io::Error::new(
            std::io::ErrorKind::NotFound,
            "DATABASE_URL is not set (see template.env)",
        )
    })?;
    let (mut client, connection) = tokio_postgres::connect(&database_url, NoTls).await?;

    tokio::spawn(async move {
        if let Err(err) = connection.await {
            eprintln!("database connection error: {err}");
        }
    });

    let report = embedded::migrations::runner()
        .run_async(&mut client)
        .await?;

    if report.applied_migrations().is_empty() {
        println!("already up to date");
    } else {
        for migration in report.applied_migrations() {
            println!("applied {migration}");
        }
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::embedded;

    #[test]
    fn embeds_every_migration_in_version_order() {
        let runner = embedded::migrations::runner();
        let migrations: Vec<(i32, String)> = runner
            .get_migrations()
            .iter()
            .map(|migration| (migration.version(), migration.name().to_string()))
            .collect();

        assert_eq!(
            migrations,
            vec![
                (0, "create_db".to_string()),
                (1, "alter_utenti".to_string()),
                (2, "migrate_istituti".to_string()),
                (3, "rename_id_utente".to_string()),
                (4, "rename_id_istituto".to_string()),
                (5, "permission_system".to_string()),
                (6, "book_istituto_enum".to_string()),
            ]
        );
    }
}