# Lab 0: Create the knowledge base

**Time:** about 15 minutes, most of it waiting for creation and the first sync.

**Goal:** build the document library your agent searches. You'll put the PDF from the course's `data/` folder (`Servicing Guide_12-16-26 Final.pdf`) in S3, create an
Amazon Bedrock **knowledge base** over it, and prove it answers questions. Lab 1 plugs this knowledge base into the agent
as its `search_documents` tool (your laptop's local index can't travel to the cloud, so the agent needs a hosted one).

| File | What it is |
|------|------------|
| `setup_check.py` | Checks your Python, packages and AWS sign-in, and tells you what to fix (run it first) |
| `create_kb.py` | **Creates everything for you:** S3 bucket, IAM role, knowledge base, data source, and the first sync |
| `check_kb.py` | Asks your knowledge base a question and prints the passages it finds (no arguments needed) |
| `sync_kb.py` | Re-syncs the data source after you change the files (same as the console's Sync button) |
| `delete_kb.py` | Deletes everything `create_kb.py` made (asks first; `--dry-run` only shows what exists). Use it in [lab-cleanup](../lab-cleanup/README.md) |
| `lab_log.py` | Small helper the scripts share: it copies everything a script prints into a log file |
| `output/` | Created when you run the scripts: `kb_resources.json` (what was created), one `.log` per script, and `file_updates.log` (edits to other labs' files) |

## Before you start

- AWS credentials work: `aws sts get-caller-identity` (use an IAM user, not root: AWS doesn't let the root user create a knowledge base)
- Use **us-east-1** for everything (the labs assume it)
- The user needs permission to create S3 buckets, IAM roles and knowledge bases. The administrator user from the README's "Start here" has it.

## Option A (recommended): create it with one command

Run this from the `agentcore-labs` folder:

```bash
python lab0/create_kb.py
```

It prints each step with the time since it started, plus the IDs and ARNs of everything it uses, so you can find each
resource in the console. It takes roughly 5 to 10 minutes; the longest waits are the knowledge base becoming active and
the sync (about 2 minutes for this one document):

1. **S3 bucket:** creates `agentcore-lab-kb-<your-account-id>-us-east-1` (public access blocked) and uploads the files in `data/` to its `data/` folder
2. **IAM role:** creates `AgentCoreLabKnowledgeBaseRole`, which lets the knowledge base read only that bucket's `data/` folder
3. **Knowledge base:** creates a *managed* knowledge base (AgentCore runs storage, indexing and retrieval for you; no vector database to set up) and an S3 data source
4. **Sync:** indexes your files and waits until it's finished
5. **Settings:** saves what it made to `lab0/output/kb_resources.json`, then **edits the `KB_ID` line in the `settings.py` of Labs 1, 2, 6 and 7** so you don't paste it by hand. It tells you exactly what it changed: the file, the line, the old value and the new one

It's safe to run again: anything that already exists is reused. Then test it:

```bash
python lab0/check_kb.py "What is a notice of error?"
```

`check_kb.py` prints who you're signed in as, the knowledge base's name, ARN and status, each data source with its last
sync (documents scanned, indexed, failed), and then the answer: `OK`, how many results came back, and for each one its
similarity score, the full S3 source and a snippet of the text. That's exactly what the agent's `search_documents` tool
will return in Lab 1. If something is wrong (no sync yet, a failed document), this output usually tells you why.

A run prints these things, in order (your IDs will differ):

```
==> 0/5 Who and where          your signed-in user ARN, account, region, files to upload
==> 1/5 S3 bucket ...          bucket ARN, and each file as s3://bucket/data/<file> with its size
==> 2/5 IAM role ...           role ARN, what it trusts, and its S3 permissions
==> 3/5 Knowledge base ...     knowledge base ID and ARN, embedding type, service role, data source ID and S3 path
==> 4/5 Syncing ...            ingestion job ID, status changes, and documents scanned / new / modified / failed
==> 5/5 Saving ...             which settings.py files got your KB_ID
```

and ends with a summary of everything that now exists in your account:

```
Done. What exists in your account now:
  knowledge base  ABCDE12345
                  arn:aws:bedrock:us-east-1:<account>:knowledge-base/ABCDE12345
  data source     ABCDEFGHIJ  (reads s3://agentcore-lab-kb-<account>-us-east-1/data/)
  S3 bucket       agentcore-lab-kb-<account>-us-east-1
                  arn:aws:s3:::agentcore-lab-kb-<account>-us-east-1
  IAM role        arn:aws:iam::<account>:role/AgentCoreLabKnowledgeBaseRole
```

Running it again is safe, but it re-uploads the file and re-syncs, so the sync reports `modified=1`.

Check that `KB_ID` in `lab1/settings.py` is now your ID. `check_kb.py` and `sync_kb.py` read the knowledge base ID from
`output/kb_resources.json`, so you don't need to pass it. (For a knowledge base you made in the console, pass its ID as the
first argument.)

Read `create_kb.py` once: it's about 150 lines, and every call in it is one the AWS console makes for you. That's a good
way to learn what a knowledge base is made of.

Everything it saves goes in one place, the **`lab0/output/`** folder (see the next section).

## The output folder: saved resources and logs

The first time you run a script, it creates `lab0/output/`:

| File | What's in it |
|------|--------------|
| `kb_resources.json` | The IDs and ARNs of what `create_kb.py` made: knowledge base, data source, bucket, role, account and region. `check_kb.py` and `sync_kb.py` read the knowledge base ID from it, and `delete_kb.py` uses it to know what to remove |
| `create_kb.log` | Everything `create_kb.py` printed, run after run |
| `check_kb.log` | Everything `check_kb.py` printed |
| `sync_kb.log` | Everything `sync_kb.py` printed |
| `delete_kb.log` | Everything `delete_kb.py` printed, including what it deleted and your `yes` or `no` answer |
| `file_updates.log` | **One line for every edit Lab 0 makes to a file in another lab**, so nothing changes in your later labs without a record |

- Each script **prints to your terminal and writes the same text to its log**. New runs are *added* to the end of the log,
  each starting with a header line like `===== 2026-12-22 20:10:05 | python create_kb.py =====`, so you keep a history.
- If a script fails, the error message is in the log too. Open the log when you ask for help or look for a resource ID or ARN later.
- Don't delete `kb_resources.json` until you're finished with the course. `delete_kb.py` removes it for you when it
  finishes; the logs stay so you can see what was deleted.
- The logs and `kb_resources.json` contain your AWS account number and resource ARNs. They aren't secrets, but don't post
  them publicly. The folder is in `.gitignore`, so they won't be committed.

### Files in other labs that Lab 0 changes

Lab 0 is the only lab that edits files belonging to *other* labs: step 5 of `create_kb.py` sets `KB_ID` in the
`settings.py` of Labs 1, 2, 6 and 7. Because that changes files you haven't opened yet, it is always reported, in the terminal, in
`create_kb.log` and in `file_updates.log`:

```
==> 5/5 Writing your knowledge base ID into the later labs' settings.py files
  these files belong to other labs; this script edits only the KB_ID line in each:
  [UPDATED  ] lab1/settings.py:3  KB_ID: "<your knowledge base ID>" -> "ABCDE12345"
  [UPDATED  ] lab2/settings.py:3  KB_ID: "<your knowledge base ID>" -> "ABCDE12345"
  [UPDATED  ] lab6/settings.py:3  KB_ID: "<your knowledge base ID>" -> "ABCDE12345"
  [UPDATED  ] lab6/settings.py:3  KB_ID: "<your knowledge base ID>" -> "ABCDE12345"
  4 updated, 0 already correct, 0 skipped
```

| Status | Meaning |
|--------|---------|
| `UPDATED` | The line was changed. The old and new values are shown |
| `UNCHANGED` | The line already had the right value (for example when you run the script again) |
| `SKIPPED` | The file or the `KB_ID = "..."` line wasn't found, so nothing was changed. The script warns you: set `KB_ID` by hand in that file |

`file_updates.log` keeps one line per edit with the time, status, file and line, old and new value, and which script did it.
`delete_kb.py` never edits other labs' files, but when it finishes it lists the files that still point at the deleted
knowledge base.

## Option B: create it in the console

Prefer clicking? Same result, a few more steps.

**1. Put the document in S3.** Bucket names are global, so pick your own unique name:

```bash
export BUCKET=my-agentcore-lab-kb-<your-initials>-<random-digits>
aws s3 mb s3://$BUCKET --region us-east-1
aws s3 cp data/ s3://$BUCKET/data/ --recursive      # run from the agentcore-labs folder
aws s3 ls s3://$BUCKET/data/          # you should see the PDF
```

**2. Create the managed knowledge base.**

1. Open the AWS console in **us-east-1** and go to **Amazon Bedrock AgentCore → Built-in tools → Knowledge Base**.
2. Choose **Create Managed Knowledge Base** and give it a name.
3. Leave the embedding model on **Managed** (the default). Under IAM permissions choose **Create and use a new service role**.
4. Under **Data source**, name it, pick **Amazon S3** as the type, and point it at your bucket (`$BUCKET`). To index only
   the `data/` folder, set an **inclusion prefix** of `data`.
5. Leave parsing and chunking on the defaults.
6. Choose **Create Knowledge Base** and wait 2 to 5 minutes until the status is ready.
7. **Copy the Knowledge base ID** (about 10 characters, such as `ABCDE12345`) and paste it into `KB_ID` in the `settings.py` of Labs 1, 2, 6 and 7.

**3. Sync the data source.** Creating the knowledge base doesn't read your files until you sync. Open the knowledge base,
select the data source and choose **Sync**, or run `python lab0/sync_kb.py <KB_ID>` (or just `python lab0/sync_kb.py` if you used Option A). It starts the sync and prints the
status every 10 seconds. Whenever you add, change or delete files in S3, sync again.

**4. Test it:** `python lab0/check_kb.py <KB_ID> "What is a notice of error?"`

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Something failed and you don't know why | the error is easy to lose in a long terminal | open the script's log in `lab0/output/` (for example `create_kb.log`) and read the last lines |
| `No results` | sync hasn't finished, or no file under the prefix | wait for the sync to complete; check `aws s3 ls s3://$BUCKET/data/` and the inclusion prefix |
| `create_kb.py` says `AccessDenied` creating a role, bucket or knowledge base | your user lacks IAM, S3 or Bedrock permissions, or you're the root user | use the administrator user from the README's "Start here" |
| `sync_kb.py` ends with FAILED | the S3 bucket or prefix isn't readable, or the file type isn't supported | read the failure reason it prints; check the bucket name and the `data` prefix in the data source |
| `AccessDeniedException` on retrieve | your own credentials can't call `bedrock:Retrieve` | add that permission for your user |
| `ValidationException ... vectorSearchConfiguration` | managed knowledge bases use `managedSearchConfiguration` | `check_kb.py` and the lab `main.py` files already try both |
| Bucket and knowledge base in different Regions | S3 bucket must be in the same Region | recreate the bucket in us-east-1 |
| Bucket name already taken (Option B) | S3 names are global | add more random digits. `create_kb.py` puts your account ID in the name, so it avoids this |
| `create_kb.py` prints `role not ready yet, retrying` | a brand-new IAM role takes a few seconds to become usable | nothing: it retries by itself |
| `create_kb.py` stopped partway | a network or permission problem | fix the cause and run it again: it reuses what it already made |

## Cost and cleanup

A knowledge base can bill while it exists, so check the current pricing and delete it when you finish the course ([lab-cleanup](../lab-cleanup/README.md)).
If you used Option A: `python lab0/delete_kb.py --dry-run` shows exactly what exists (IDs, ARNs, the bucket's object count),
and `python lab0/delete_kb.py` removes the knowledge base, the bucket and the role after you type `yes`. If you used Option B,
delete the knowledge base in the console, then the S3 bucket.

## AWS references

- [Create a managed knowledge base](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-managed-create.html): the console and API steps used above
- [Connect a data source](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-managed-connect-ds.html) and the [Amazon S3 connector](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-managed-ds-s3.html)
- [Sync your data with your knowledge base](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-data-source-sync-ingest.html)
- [Query a knowledge base and retrieve data](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-retrieve.html): the `Retrieve` API the agent calls
- [Create a knowledge base with a vector store you manage](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-create.html): the "custom" alternative (uses `vectorSearchConfiguration`)
