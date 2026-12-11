# Keki Tamu Database Recovery Drill

## Recovery Point Objective (RPO)
Our Recovery Point Objective (RPO) is **24 hours**, because automated `pg_dump` backups run once daily at 02:00 AM, meaning at most one day of orders could be lost in a worst-case database failure.

## Screen Recording Verification
- **2-Minute Restore Drill Video:** [Watch the Disaster Recovery Recording](https://drive.google.com/file/d/1TDJquNs3ls5L-Vk3S8cY-BwSNdrSejZ3/view?usp=sharing)

## Recovery Command Used
```bash
LATEST_BACKUP=\$(ls -t /home/femmyann/backups/keki-tamu/keki_*.sql.gz | head -n 1)
gunzip -c "\$LATEST_BACKUP" | docker exec -i keki-tamu-db-1 psql -U keki -d keki
```
