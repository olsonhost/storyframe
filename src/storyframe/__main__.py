import argparse
import sys
import json
import os
import fnmatch
import time
from .importer import import_project
from .database import get_connection
from .experiments.runner import ExperimentRunner
from .assets.runner import AssetPackRunner

def main():
    parser = argparse.ArgumentParser(prog='python -m storyframe')
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Import command
    import_parser = subparsers.add_parser('import', help='Import source material')
    import_parser.add_argument('project', help='Project slug')
    import_parser.add_argument('--dry-run', action='store_true', help='Perform no database writes')
    import_parser.add_argument('--verify', action='store_true', help='Verify existing records')

    # Status command
    status_parser = subparsers.add_parser('status', help='Project inventory report')
    status_parser.add_argument('project', help='Project slug')

    # Experiment command
    exp_parser = subparsers.add_parser('experiment', help='Image generation experiments')
    exp_subparsers = exp_parser.add_subparsers(dest='subcommand', help='Experiment subcommands')

    # Experiment validate
    exp_val_parser = exp_subparsers.add_parser('validate', help='Validate experiment definition')
    exp_val_parser.add_argument('project', help='Project slug')
    exp_val_parser.add_argument('slug', help='Experiment slug')

    # Experiment run
    exp_run_parser = exp_subparsers.add_parser(
        'run', 
        help='Run experiments sequentially',
        description='Execute one or more experiments sequentially. Supports wildcard patterns (*, ?, []) in the slug. '
                    'Patterns match experiment slugs (excluding .yaml extension). '
                    'Quote patterns to avoid shell expansion.'
    )
    exp_run_parser.add_argument('project', help='Project slug')
    exp_run_parser.add_argument('slug', help='Experiment slug or wildcard pattern')
    exp_run_parser.add_argument('--dry-run', action='store_true', help='Validate and estimate only')
    exp_run_parser.add_argument('--execute', action='store_true', help='Perform live generation request')

    # Experiment list
    exp_list_parser = exp_subparsers.add_parser('list', help='List experimental jobs')
    exp_list_parser.add_argument('project', help='Project slug')

    # Experiment show
    exp_show_parser = exp_subparsers.add_parser('show', help='Show job details')
    exp_show_parser.add_argument('job_id', type=int, help='Job ID')

    # Usage command
    usage_parser = subparsers.add_parser('usage', help='Project usage report')
    usage_parser.add_argument('project', help='Project slug')

    # Asset Pack command
    ap_parser = subparsers.add_parser('asset-pack', help='Asset pack generator')
    ap_subparsers = ap_parser.add_subparsers(dest='subcommand', help='Asset pack subcommands')

    # Asset Pack list
    ap_list_parser = ap_subparsers.add_parser('list', help='List asset packs')
    ap_list_parser.add_argument('project', help='Project slug')

    # Asset Pack validate
    ap_val_parser = ap_subparsers.add_parser('validate', help='Validate asset pack definition')
    ap_val_parser.add_argument('project', help='Project slug')
    ap_val_parser.add_argument('slug', help='Asset pack slug')

    # Asset Pack plan
    ap_plan_parser = ap_subparsers.add_parser('plan', help='Preview execution plan')
    ap_plan_parser.add_argument('project', help='Project slug')
    ap_plan_parser.add_argument('slug', help='Asset pack slug')
    ap_plan_parser.add_argument('--shot', help='Select individual shot')

    # Asset Pack run
    ap_run_parser = ap_subparsers.add_parser('run', help='Run asset pack generation')
    ap_run_parser.add_argument('project', help='Project slug')
    ap_run_parser.add_argument('slug', help='Asset pack slug')
    ap_run_parser.add_argument('--shot', help='Run individual shot')
    ap_run_parser.add_argument('--resume', action='store_true', help='Resume incomplete execution')
    ap_run_parser.add_argument('--execute', action='store_true', help='Perform live generation requests')

    # Asset Pack status
    ap_status_parser = ap_subparsers.add_parser('status', help='Display pack status')
    ap_status_parser.add_argument('project', help='Project slug')
    ap_status_parser.add_argument('slug', help='Asset pack slug')

    args = parser.parse_args()

    if args.command == 'import':
        handle_import(args)
    elif args.command == 'status':
        handle_status(args)
    elif args.command == 'experiment':
        handle_experiment(args)
    elif args.command == 'usage':
        handle_usage(args)
    elif args.command == 'asset-pack':
        handle_asset_pack(args)
    else:
        parser.print_help()

def handle_import(args):
    print(f"Importing project '{args.project}'...")
    if args.dry_run:
        print("(Dry run mode enabled)")
    if args.verify:
        print("(Verification mode enabled)")

    result = import_project(args.project, dry_run=args.dry_run, verify_only=args.verify)

    if result.errors:
        print("\nErrors encountered:")
        for err in result.errors:
            print(f"  - {err}")
        sys.exit(1)

    print(f"\nImport Summary for '{args.project}':")
    print(f"  - New books: {len(result.new_books)}")
    for b in result.new_books:
        print(f"    + {b['slug']} ({b['title']})")
        
    print(f"  - Unchanged books: {len(result.unchanged_books)}")
    
    if result.changed_books:
        print(f"  - Changed books detected: {len(result.changed_books)}")
        for b in result.changed_books:
            print(f"    ! {b['slug']}: {', '.join(b['changes'])}")

    if not args.dry_run and not args.verify:
        print("\nDatabase updated successfully.")

def handle_status(args):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM projects WHERE slug = %s", (args.project,))
        project = cursor.fetchone()
        if not project:
            print(f"Project '{args.project}' not found.")
            sys.exit(1)

        cursor.execute("SELECT * FROM books WHERE project_id = %s ORDER BY sequence_number", (project['id'],))
        books = cursor.fetchall()

        print(f"Project: {project['name']} ({project['slug']})")
        print(f"Status: {len(books)} books registered.\n")

        total_words = 0
        total_duration_ms = 0
        total_size_bytes = 0

        print(f"{'Seq':<4} {'Slug':<15} {'Title':<25} {'Words':>8} {'Duration':>10} {'Status'}")
        print("-" * 75)
        for b in books:
            duration_sec = b['audio_duration_ms'] / 1000
            h = int(duration_sec // 3600)
            m = int((duration_sec % 3600) // 60)
            s = int(duration_sec % 60)
            duration_str = f"{h:02}:{m:02}:{s:02}"
            
            print(f"{b['sequence_number']:<4} {b['slug']:<15} {b[ 'title']:<25} {b['word_count']:>8,} {duration_str:>10} Registered")
            
            total_words += b['word_count']
            total_duration_ms += b['audio_duration_ms']
            
            # Extract file size from metadata if available
            if b['metadata_json']:
                meta = json.loads(b['metadata_json'])
                total_size_bytes += meta.get('manuscript', {}).get('size_bytes', 0)
                total_size_bytes += meta.get('audio', {}).get('size_bytes', 0)

        total_sec = total_duration_ms / 1000
        th = int(total_sec // 3600)
        tm = int((total_sec % 3600) // 60)
        ts = int(total_sec % 60)
        
        print("-" * 75)
        print(f"{'TOTAL':<45} {total_words:>8,} {th:02}:{tm:02}:{ts:02}")
        print(f"Total Source Size: {total_size_bytes / (1024*1024):.2f} MB")

    finally:
        conn.close()

def discover_experiment_slugs(project_slug):
    definitions_dir = os.path.join('projects', project_slug, 'experiments', 'definitions')
    if not os.path.exists(definitions_dir):
        return []
    
    slugs = []
    try:
        for filename in os.listdir(definitions_dir):
            if filename.endswith('.yaml'):
                slugs.append(filename[:-5])
    except Exception:
        return []
    return sorted(slugs)

def handle_experiment_batch_run(args, matched_slugs):
    start_time = time.time()
    num_matched = len(matched_slugs)
    
    print("StoryFrame Experiment Batch")
    print("===========================")
    print()
    print(f"Project: {args.project}")
    print(f"Pattern: {args.slug}")
    print(f"Mode: {'EXECUTE' if args.execute else 'DRY-RUN'}")
    print()
    print(f"Matched experiments: {num_matched}")
    print()
    for slug in matched_slugs:
        print(f"  {slug}")
    print()
    
    total_budget = 0.0
    for slug in matched_slugs:
        runner = ExperimentRunner(args.project, slug)
        errors = runner.load()
        if not errors:
            budget = runner.definition.get('budget', {})
            total_budget += float(budget.get('max_estimated_cost_usd', 0))

    print(f"Combined configured budget: ${total_budget:.2f}")
    print()
    
    successful = []
    failed = []
    
    try:
        for i, slug in enumerate(matched_slugs, 1):
            print(f"[{i}/{num_matched}] Running {slug}")
            runner = ExperimentRunner(args.project, slug)
            errors = runner.load()
            if errors:
                print(f"Errors loading experiment '{slug}':")
                for err in errors:
                    print(f"  - {err}")
                failed.append(slug)
                print()
                continue
            
            if args.execute:
                result = runner.run(execute=True)
                if result['success']:
                    print(f"\nSuccess! Job ID: {result['job_id']}")
                    print("Generated images:")
                    for img in result['images']:
                        print(f"  - {img}")
                    successful.append(slug)
                else:
                    print("\nExecution failed:")
                    for err in result.get('errors', []):
                        print(f"  - {err}")
                    if result.get('error'):
                        print(f"  - {result['error']}")
                    failed.append(slug)
            else:
                result = runner.dry_run()
                print_validation_result(result)
                if result['success']:
                    successful.append(slug)
                else:
                    failed.append(slug)
            print()
    except KeyboardInterrupt:
        print("\nBatch interrupted by user.")
    
    elapsed_time = time.time() - start_time
    minutes = int(elapsed_time // 60)
    seconds = int(elapsed_time % 60)
    
    print("BATCH COMPLETE")
    print("==============")
    print()
    print(f"Matched:      {num_matched}")
    print(f"Successful:   {len(successful)}")
    print(f"Failed:        {len(failed)}")
    print(f"Elapsed time: {minutes}m {seconds}s")
    
    if failed:
        print()
        print("Failed experiments:")
        for slug in failed:
            print(f"  {slug}")
            
    if failed:
        sys.exit(1)

def handle_asset_pack(args):
    if args.subcommand == 'list':
        slugs = AssetPackRunner.discover_pack_slugs(args.project)
        print(f"Asset Packs for project '{args.project}':")
        if not slugs:
            print("  (None found)")
        for slug in slugs:
            print(f"  - {slug}")
        return

    runner = AssetPackRunner(args.project, args.slug)
    errors = runner.load()
    if errors:
        print(f"Errors loading asset pack '{args.slug}':")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)

    if args.subcommand == 'validate':
        result = runner.validate()
        print_ap_validation_result(result)
        if not result['success']:
            sys.exit(1)

    elif args.subcommand == 'plan':
        result = runner.plan(shot_id=args.shot)
        if not result['success']:
            print("Plan generation failed:")
            for err in result.get('errors', []):
                print(f"  - {err}")
            sys.exit(1)
        print_ap_plan(result['plan'])

    elif args.subcommand == 'run':
        if args.execute:
            print(f"Running asset pack '{args.slug}'...")
            result = runner.run(execute=True, shot_id=args.shot, resume=args.resume)
            if result['success']:
                print("\nExecution complete.")
                print(f"Execution ID: {result['execution_id']}")
                for r in result['results']:
                    shot_res = r['result']
                    print(f"  Shot '{r['shot_id']}': {'SUCCESS' if shot_res['success'] else 'FAILED'}")
                    if shot_res['success']:
                        print(f"    Job ID: {shot_res['job_id']}")
                        for img in shot_res['images']:
                            print(f"    - {img}")
            else:
                print("\nExecution failed or incomplete.")
                print(f"Execution ID: {result['execution_id']}")
                for r in result['results']:
                    print(f"  Shot '{r['shot_id']}': {'SUCCESS' if r['result']['success'] else 'FAILED'}")
                sys.exit(1)
        else:
            result = runner.run(execute=False, shot_id=args.shot, resume=args.resume)
            print("\nDRY-RUN: Resolved execution plan")
            for r in result['results']:
                print(f"  Shot '{r['shot_id']}': {'READY' if r['result']['success'] else 'VALIDATION FAILED'}")
                if not r['result']['success']:
                    for err in r['result'].get('errors', []):
                         print(f"    - {err}")
            print("\nUse --execute to perform live generation.")

    elif args.subcommand == 'status':
        status = runner.get_status()
        print_ap_status(status)
    else:
        print("Invalid asset-pack subcommand.")

def print_ap_validation_result(result):
    print(f"\nAsset Pack Validation: {'SUCCESS' if result['success'] else 'FAILED'}")
    if result['info'].get('total_estimated_cost'):
        print(f"Total Estimated Cost: ${result['info']['total_estimated_cost']:.2f}")
    if result['errors']:
        print("\nErrors:")
        for err in result['errors']:
            print(f"  - {err}")
    if result['warnings']:
        print("\nWarnings:")
        for wrn in result['warnings']:
            print(f"  - {wrn}")

def print_ap_plan(plan):
    print("\nAsset Pack Generation Plan")
    print("==========================")
    print(f"Pack ID:     {plan['pack_id']}")
    print(f"Name:        {plan['name']}")
    if plan['description']:
        print(f"Description: {plan['description'].strip()}")
    print(f"Output Dir:  {plan['output_directory']}")
    print(f"Provider:    {plan['provider']} ({plan['model']})")
    print()
    print(f"Shots:       {plan['total_estimated_requests']}")
    print(f"Est. Cost:   ${plan['total_estimated_cost']:.2f}")
    
    budget = plan['budget']
    print(f"Budget:      Max {budget.get('max_requests')} requests, ${budget.get('max_estimated_cost_usd'):.2f}")
    
    print("\nShots:")
    for shot in plan['shots']:
        print(f"  - {shot['id']} -> {shot['filename']}")
        print(f"    References: {len(shot['references'])}")
        for i, ref in enumerate(shot['references']):
            role = ref.get('role', 'general')
            print(f"      [{role.upper()}] {ref['path']}")
        print(f"    Prompt: {shot['prompt'][:100].replace('\n', ' ')}...")
    print()

def print_ap_status(status):
    print(f"\nAsset Pack Status: {status['pack_slug']}")
    print("===================" + "=" * len(status['pack_slug']))
    if not status['executions']:
        print("No previous execution attempts found.")
        return

    for ex in status['executions']:
        print(f"\nExecution: {ex['execution_id']}")
        print(f"  Status:    {ex['status'].upper()}")
        print(f"  Started:   {ex['created_at']}")
        print(f"  Progress:  {ex['completed_count']}/{ex['total_count']} shots completed")
        
        print("\n  Shots:")
        for s in ex['shots']:
            cost_str = f"est ${s['estimated_cost']:.2f}"
            if s['actual_cost'] > 0:
                cost_str += f", actual ${s['actual_cost']:.2f}"
            
            print(f"    - {s['shot_id']:<15} {s['status'].upper():<12} (Job {s['job_id']}, {cost_str})")
            
            if s['attempts']:
                attempts = sorted(s['attempts'].values(), key=lambda x: (x['job_id'], x['attempt_number']))
                att_info = []
                for a in attempts:
                    info = f"#{a['attempt_number']}"
                    # If there are multiple jobs, show which job this attempt belongs to
                    # (Though usually it's just one job per shot in an execution)
                    att_info.append(info)
                print(f"      Attempts: {', '.join(att_info)}")
                
            if s['images']:
                print("      Outputs:")
                for img in s['images']:
                    print(f"        + {img}")

def handle_experiment(args):
    if args.subcommand == 'validate':
        runner = ExperimentRunner(args.project, args.slug)
        errors = runner.load()
        if errors:
            print("Errors loading experiment:")
            for err in errors:
                print(f"  - {err}")
            sys.exit(1)
        
        result = runner.validate()
        print_validation_result(result)
        if not result['success']:
            sys.exit(1)

    elif args.subcommand == 'run':
        is_wildcard = any(c in args.slug for c in '*?[]')
        if is_wildcard:
            all_slugs = discover_experiment_slugs(args.project)
            matched_slugs = [s for s in all_slugs if fnmatch.fnmatchcase(s, args.slug)]
            if not matched_slugs:
                print(f"No experiments matched pattern '{args.slug}' in project '{args.project}'.")
                sys.exit(1)
            handle_experiment_batch_run(args, matched_slugs)
            return

        runner = ExperimentRunner(args.project, args.slug)
        errors = runner.load()
        if errors:
            print("Errors loading experiment:")
            for err in errors:
                print(f"  - {err}")
            sys.exit(1)
        
        if args.execute:
            print(f"Executing experiment '{args.slug}'...")
            result = runner.run(execute=True)
            if result['success']:
                print(f"\nSuccess! Job ID: {result['job_id']}")
                print("Generated images:")
                for img in result['images']:
                    print(f"  - {img}")
            else:
                print("\nExecution failed:")
                for err in result.get('errors', []):
                    print(f"  - {err}")
                if result.get('error'):
                    print(f"  - {result['error']}")
                sys.exit(1)
        else:
            # Default to dry-run
            result = runner.dry_run()
            print_validation_result(result)
            if not result['success']:
                sys.exit(1)

    elif args.subcommand == 'list':
        handle_experiment_list(args)
    elif args.subcommand == 'show':
        handle_experiment_show(args)
    else:
        print("Invalid experiment subcommand.")

def print_validation_result(result):
    print(f"\nExperiment Validation: {'SUCCESS' if result['success'] else 'FAILED'}")
    
    if result['info'].get('cost'):
        cost = result['info']['cost']
        print(f"\nEstimated Cost: {cost['estimated_cost']:.4f} {cost['currency']}")
        print(f"Estimated Tokens: {cost['input_tokens']} input, {cost['output_tokens']} output")

    if result['info'].get('references'):
        refs = result['info']['references']
        print(f"\nReference Images ({len(refs)}):")
        for r in refs:
            print(f"  - {r.path} ({r.width}x{r.height}, {r.mime_type}, {r.size_bytes/1024:.1f} KB)")

    if result['errors']:
        print("\nErrors:")
        for err in result['errors']:
            print(f"  - {err}")
            
    if result['warnings']:
        print("\nWarnings:")
        for wrn in result['warnings']:
            print(f"  - {wrn}")
            
    if result['info'].get('dry_run'):
        print("\n(Dry run mode: No API calls or database writes performed)")

def handle_experiment_list(args):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        # Find project
        cursor.execute("SELECT id FROM projects WHERE slug = %s", (args.project,))
        project = cursor.fetchone()
        if not project:
            print(f"Project '{args.project}' not found.")
            return

        # List experimental jobs
        sql = """
        SELECT j.id, j.model, j.status, j.estimated_cost, j.currency, j.created_at,
               (SELECT COUNT(*) FROM images i JOIN job_attempts ja ON i.job_attempt_id = ja.id WHERE ja.job_id = j.id) as image_count
        FROM jobs j
        WHERE j.project_id = %s AND j.job_type = 'experiment_image_gen'
        ORDER BY j.created_at DESC
        """
        cursor.execute(sql, (project['id'],))
        jobs = cursor.fetchall()
        
        if not jobs:
            print(f"No experimental jobs found for project '{args.project}'.")
            return

        print(f"\nExperimental Jobs for '{args.project}':")
        print(f"{'ID':<6} {'Created':<20} {'Model':<25} {'Status':<12} {'Images':<8} {'Est. Cost'}")
        print("-" * 85)
        
        status_map = {0: 'Created', 1: 'Queued', 2: 'Done', 3: 'Processing', 9: 'Error'}
        
        for j in jobs:
            status_str = status_map.get(j['status'], str(j['status']))
            created_str = j['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            cost_str = f"{j['estimated_cost']:.4f} {j['currency']}"
            print(f"{j['id']:<6} {created_str:<20} {j['model']:<25} {status_str:<12} {j['image_count']:<8} {cost_str}")

    finally:
        conn.close()

def handle_experiment_show(args):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM jobs WHERE id = %s", (args.job_id,))
        job = cursor.fetchone()
        if not job:
            print(f"Job {args.job_id} not found.")
            return
            
        print(f"\nJob {job['id']} Details:")
        print(f"  Project ID: {job['project_id']}")
        print(f"  Type:       {job['job_type']}")
        print(f"  Provider:   {job['provider']}")
        print(f"  Model:      {job['model']}")
        print(f"  Status:     {job['status']}")
        print(f"  Estimated Cost: {job['estimated_cost']} {job['currency']}")
        print(f"  Created At: {job['created_at']}")
        print(f"  Prompt:\n{job['prompt']}")
        
        # Attempts
        cursor.execute("SELECT * FROM job_attempts WHERE job_id = %s ORDER BY attempt_number", (job['id'],))
        attempts = cursor.fetchall()
        for att in attempts:
            print(f"\n  Attempt {att['attempt_number']}:")
            print(f"    Status:      {att['status']}")
            print(f"    Duration:    {att['duration_ms']} ms")
            print(f"    Error:       {att['error_message']}")
            
            # Images for this attempt
            cursor.execute("SELECT * FROM images WHERE job_attempt_id = %s", (att['id'],))
            images = cursor.fetchall()
            if images:
                print("    Images:")
                for img in images:
                    print(f"      - {img['local_path']} ({img['width']}x{img['height']}, {img['mime_type']})")
    finally:
        conn.close()

def handle_usage(args):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        # Find project
        cursor.execute("SELECT id, name FROM projects WHERE slug = %s", (args.project,))
        project = cursor.fetchone()
        if not project:
            print(f"Project '{args.project}' not found.")
            return

        sql = """
        SELECT ul.provider, ul.model, 
               COUNT(*) as request_count,
               SUM(CASE WHEN j.status = 2 THEN 1 ELSE 0 END) as success_count,
               SUM(CASE WHEN j.status = 9 THEN 1 ELSE 0 END) as error_count,
               SUM(ul.image_count) as total_images,
               SUM(ul.input_tokens) as total_input_tokens,
               SUM(ul.output_tokens) as total_output_tokens,
               SUM(ul.estimated_cost) as total_est_cost,
               SUM(ul.actual_cost) as total_actual_cost,
               MAX(ul.currency) as currency
        FROM usage_ledger ul
        LEFT JOIN jobs j ON ul.job_id = j.id
        WHERE ul.project_id = %s
        GROUP BY ul.provider, ul.model
        """
        cursor.execute(sql, (project['id'],))
        usage = cursor.fetchall()
        
        print(f"\nUsage Report for '{project['name']}' ({args.project}):")
        if not usage:
            print("No usage recorded yet.")
            return
            
        print(f"{'Provider':<12} {'Model':<25} {'Reqs':>5} {'OK':>4} {'Err':>4} {'Imgs':>5} {'Tokens In':>12} {'Tokens Out':>12} {'Est. Cost'}")
        print("-" * 110)
        
        for u in usage:
            cost_str = f"{u['total_est_cost']:.4f} {u['currency']}"
            print(f"{u['provider']:<12} {u['model']:<25} {u['request_count']:>5} {u['success_count']:>4} {u['error_count']:>4} {u['total_images']:>5} {u['total_input_tokens']:>12,} {u['total_output_tokens']:>12,} {cost_str}")

    finally:
        conn.close()

if __name__ == '__main__':
    main()
