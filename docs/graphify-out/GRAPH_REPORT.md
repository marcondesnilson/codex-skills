# Graph Report - skills  (2026-12-25)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 887 nodes · 2357 edges · 61 communities (52 shown, 9 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 34 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4efd9185`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- visual_review.py
- VisualReviewTests
- ApiResponse
- properties
- acceptance-plan.schema.json
- graphify_viewer_interactions.js
- finalize_task
- DocumentationHookTest
- criteria.schema.json
- prepare
- pathlib
- viewer.js
- test_integration_regressions.py
- FinalHelperTests
- documentation_snapshot.py
- tempfile
- argparse
- properties
- properties
- properties
- SyncSkillsPythonCacheTests
- prepare_graphify.py
- hashlib
- json
- sync-skills.py
- Cache
- properties
- items
- PendingGitTest
- os
- allowed_capture_ids
- SonarCommandTest
- captures.schema.json
- task-authorization.schema.json
- scale_factor
- limits
- max_output_tokens
- SkillDistributionTests
- interface
- RTKTest
- capture_tool
- content_id
- device_or_window
- environment
- id
- path
- platform
- role
- route
- state
- theme
- viewport
- image_bound_max_height
- image_bound_max_pixels
- image_detail
- image_tokens_upper_bound_per_capture
- model
- output_usd_per_million
- project
- valid_until
- map.js

## God Nodes (most connected - your core abstractions)
1. `review_task()` - 64 edges
2. `ReviewError` - 63 edges
3. `read_task()` - 40 edges
4. `run_operation()` - 37 edges
5. `init_task()` - 35 edges
6. `finalize_task()` - 35 edges
7. `VisualReviewTests` - 34 edges
8. `DocumentationHookTest` - 33 edges
9. `write_json()` - 33 edges
10. `ApiResponse` - 28 edges

## Surprising Connections (you probably didn't know these)
- `FixtureTransport` --uses--> `ApiResponse`  [INFERRED]
  skills/frontend-visual-quality/scripts/tests/test_visual_review.py → skills/frontend-visual-quality/scripts/api_transport.py
- `VisualReviewTests` --uses--> `ApiResponse`  [INFERRED]
  skills/frontend-visual-quality/scripts/tests/test_visual_review.py → skills/frontend-visual-quality/scripts/api_transport.py
- `FinalHelperTests` --uses--> `ApiResponse`  [INFERRED]
  skills/frontend-visual-quality/scripts/tests/test_final_helper_fixes.py → skills/frontend-visual-quality/scripts/api_transport.py
- `_response_parts()` --uses--> `ApiResponse`  [INFERRED]
  skills/frontend-visual-quality/scripts/design_operations.py → skills/frontend-visual-quality/scripts/api_transport.py
- `transport()` --calls--> `ApiResponse`  [EXTRACTED]
  skills/frontend-visual-quality/scripts/tests/test_final_helper_fixes.py → skills/frontend-visual-quality/scripts/api_transport.py

## Import Cycles
- None detected.

## Communities (61 total, 9 thin omitted)

### Community 0 - "visual_review.py"
Cohesion: 0.06
Nodes (116): canonical_hash(), _check_evidence_valid(), current_acceptance(), invalidate_acceptance(), _pending_report(), record_build_context(), record_check(), _report_text() (+108 more)

### Community 1 - "VisualReviewTests"
Cohesion: 0.11
Nodes (9): interrupt(), FixtureTransport, png_bytes(), response_bytes(), tree_snapshot(), valid_result(), VisualReviewTests, __call__() (+1 more)

### Community 2 - "ApiResponse"
Cohesion: 0.07
Nodes (11): ApiResponse, NoRedirectHandler, _request_id(), send_json_request(), send_response(), DesignOperationTests, transport(), transport() (+3 more)

### Community 3 - "properties"
Cohesion: 0.05
Nodes (41): maximum, minimum, type, properties, maximum, minimum, type, maximum (+33 more)

### Community 4 - "acceptance-plan.schema.json"
Cohesion: 0.05
Nodes (37): additionalProperties, enum, items, minItems, type, items, minItems, type (+29 more)

### Community 5 - "graphify_viewer_interactions.js"
Cohesion: 0.07
Nodes (13): assert, context, doc, Document, el(), Element, fs, html (+5 more)

### Community 6 - "finalize_task"
Cohesion: 0.17
Nodes (4): finalize_task(), EvidenceRegressionTests, transport(), AcceptanceGateTests

### Community 8 - "criteria.schema.json"
Cohesion: 0.09
Nodes (26): additionalProperties, items, minItems, type, items, maxItems, minItems, type (+18 more)

### Community 9 - "prepare"
Cohesion: 0.16
Nodes (4): prepare(), GraphifySharingTest, fake_graphify(), GraphifyVisualTest

### Community 11 - "viewer.js"
Cohesion: 0.28
Nodes (20): button(), changed(), clearDetails(), color(), details(), detailSection(), drill(), element() (+12 more)

### Community 13 - "FinalHelperTests"
Cohesion: 0.17
Nodes (4): FinalHelperTests, transport(), append(), invalid_jpeg()

### Community 14 - "documentation_snapshot.py"
Cohesion: 0.19
Nodes (11): changed_code(), check_time(), children(), code_path(), code_snapshot(), discover(), document_snapshot(), git() (+3 more)

### Community 15 - "tempfile"
Cohesion: 0.23
Nodes (10): atomic(), manage(), binary_path(), config_path(), download(), is_external(), is_owned(), main() (+2 more)

### Community 16 - "argparse"
Cohesion: 0.24
Nodes (8): command(), main(), main(), snapshot(), check(), inspect_cache(), main(), measure()

### Community 17 - "properties"
Cohesion: 0.12
Nodes (17): minimum, type, format, type, exclusiveMinimum, type, exclusiveMinimum, type (+9 more)

### Community 18 - "properties"
Cohesion: 0.12
Nodes (17): additionalProperties, properties, required, type, model_capabilities, source_url, structured_outputs, verified_at (+9 more)

### Community 19 - "properties"
Cohesion: 0.12
Nodes (16): minLength, type, minLength, type, exclusiveMinimum, type, properties, authorization_id (+8 more)

### Community 20 - "SyncSkillsPythonCacheTests"
Cohesion: 0.34
Nodes (3): sha256(), snapshot(), SyncSkillsPythonCacheTests

### Community 21 - "prepare_graphify.py"
Cohesion: 0.26
Nodes (10): cli(), configure_ignore(), extract(), load_viewer(), main(), nonempty(), register(), render_visual() (+2 more)

### Community 22 - "hashlib"
Cohesion: 0.26
Nodes (7): inspect(), skill_name(), build_data(), bundle_hash(), node_kind(), render(), source_path()

### Community 23 - "json"
Cohesion: 0.33
Nodes (9): baseline(), context(), graph_digest(), load_snapshot(), main(), nonempty(), review(), review_project() (+1 more)

### Community 24 - "sync-skills.py"
Cohesion: 0.30
Nodes (9): digest(), distributable_files(), has_symlink_parent(), is_python_cache(), load_state(), main(), sync_file(), sync_skills() (+1 more)

### Community 26 - "properties"
Cohesion: 0.20
Nodes (10): pattern, type, properties, type, build_fingerprint, pair_id, reference_target, user_selected_target (+2 more)

### Community 27 - "items"
Cohesion: 0.25
Nodes (8): items, minItems, type, additionalProperties, required, type, properties, captures

### Community 29 - "os"
Cohesion: 0.52
Nodes (4): git(), inventory(), main(), text()

### Community 30 - "allowed_capture_ids"
Cohesion: 0.29
Nodes (7): items, minItems, type, uniqueItems, minLength, type, allowed_capture_ids

### Community 32 - "captures.schema.json"
Cohesion: 0.40
Nodes (4): additionalProperties, required, $schema, type

### Community 33 - "task-authorization.schema.json"
Cohesion: 0.40
Nodes (4): additionalProperties, required, $schema, type

### Community 34 - "scale_factor"
Cohesion: 0.50
Nodes (4): scale_factor, exclusiveMinimum, maximum, type

### Community 35 - "limits"
Cohesion: 0.50
Nodes (4): additionalProperties, required, type, limits

### Community 36 - "max_output_tokens"
Cohesion: 0.50
Nodes (4): maximum, minimum, type, max_output_tokens

### Community 38 - "interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 40 - "capture_tool"
Cohesion: 0.67
Nodes (3): minLength, type, capture_tool

### Community 41 - "content_id"
Cohesion: 0.67
Nodes (3): minLength, type, content_id

### Community 42 - "device_or_window"
Cohesion: 0.67
Nodes (3): minLength, type, device_or_window

### Community 43 - "environment"
Cohesion: 0.67
Nodes (3): minLength, type, environment

### Community 44 - "id"
Cohesion: 0.67
Nodes (3): minLength, type, id

### Community 45 - "path"
Cohesion: 0.67
Nodes (3): minLength, type, path

### Community 46 - "platform"
Cohesion: 0.67
Nodes (3): enum, type, platform

### Community 47 - "role"
Cohesion: 0.67
Nodes (3): role, enum, type

### Community 48 - "route"
Cohesion: 0.67
Nodes (3): route, minLength, type

### Community 49 - "state"
Cohesion: 0.67
Nodes (3): state, minLength, type

### Community 50 - "theme"
Cohesion: 0.67
Nodes (3): theme, minLength, type

### Community 51 - "viewport"
Cohesion: 0.67
Nodes (3): viewport, pattern, type

### Community 52 - "image_bound_max_height"
Cohesion: 0.67
Nodes (3): minimum, type, image_bound_max_height

### Community 53 - "image_bound_max_pixels"
Cohesion: 0.67
Nodes (3): minimum, type, image_bound_max_pixels

### Community 54 - "image_detail"
Cohesion: 0.67
Nodes (3): enum, type, image_detail

### Community 55 - "image_tokens_upper_bound_per_capture"
Cohesion: 0.67
Nodes (3): minimum, type, image_tokens_upper_bound_per_capture

### Community 56 - "model"
Cohesion: 0.67
Nodes (3): minLength, type, model

### Community 57 - "output_usd_per_million"
Cohesion: 0.67
Nodes (3): exclusiveMinimum, type, output_usd_per_million

### Community 58 - "project"
Cohesion: 0.67
Nodes (3): minLength, type, project

### Community 59 - "valid_until"
Cohesion: 0.67
Nodes (3): valid_until, format, type

## Knowledge Gaps
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DocumentationHookTest` connect `DocumentationHookTest` to `pathlib`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Should `visual_review.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05742418961310561 - nodes in this community are weakly interconnected._
- **Why does `review_task()` connect `visual_review.py` to `VisualReviewTests`, `finalize_task`, `FinalHelperTests`, `json`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Should `VisualReviewTests` be split into smaller, more focused modules?**
  _Cohesion score 0.11014492753623188 - nodes in this community are weakly interconnected._
- **Why does `properties` connect `properties` to `properties`, `properties`, `allowed_capture_ids`, `task-authorization.schema.json`, `limits`, `max_output_tokens`, `model`, `project`, `valid_until`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `ApiResponse` be split into smaller, more focused modules?**
  _Cohesion score 0.07188160676532769 - nodes in this community are weakly interconnected._
- **Should `properties` be split into smaller, more focused modules?**
  _Cohesion score 0.04878048780487805 - nodes in this community are weakly interconnected._