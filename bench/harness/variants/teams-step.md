2. **Build.** List the tasks the spec needs. If they split into two or more
   parts that touch different files, build the parts in parallel: with Agent
   Teams available, create a team and spawn one teammate per part; otherwise
   dispatch one background subagent per part. Give each part its own git
   worktree on a branch from `feat/<slug>`, the spec path, the files it owns
   and the interface it must meet, and tell it to work test-first and commit.
   When all parts are done, merge their branches into `feat/<slug>`, run the
   full suite, fix, and commit. A part too small to split, or work with no
   independent parts, you build yourself: for each task write the failing
   test, make it pass, run the full suite, commit. The spec is the plan.
