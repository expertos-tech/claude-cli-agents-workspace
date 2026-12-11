# Move the container stacks from custom/my-docker/ to custom/my-dockers/

**Session:** rq-docker-fix | rq-my-dockers

This prompt is a development environment; our only concern is the security of the data.

## 1. Objective

The core of this workspace keeps the general containers in `custom/my-dockers/<stack>/`, each run as the compose
project `my-dockers-<stack>`. This workspace still keeps them in the old folder `custom/my-docker/`, run as
`my-docker-<stack>`, which the core no longer reads. Move every stack, with its data, to the new folder and project,
start again the stacks that were running, and leave the rename as one fix commit for the person's merge, with nothing
of the person's data lost.

The stacks of `custom/my-docker/` when `aiwp docker-fix` recorded this request (each folder holding a
`compose.yaml`):

{{stacks}}

## 3. Business rules

Per stack, in this order: BR-1, BR-2, BR-3, BR-4 and BR-5. BR-6, BR-7 and BR-8 hold throughout.

- BR-1: Inventory. Whether the old project `my-docker-<stack>` is running (active) or not (stopped); the named volumes
  compose derived from the project (`my-docker-<stack>_<volume>`); every reference to the old folder or the old
  project in `custom/` (`name:`, `container_name`, labels, paths, the stacks' `README.md`, `custom/projects.md`). A
  volume with its own `name:` or `external: true` is not derived from the project: it and its references stay as they
  are. The checks of BR-8 that can run before a stop run here.
- BR-2: The fix commit, on a work branch of `custom/` opened by the product's flow of `custom/`, never on `developer`
  or `main` directly: the folder `my-docker/` renamed to `my-dockers/` with its history, `name: my-dockers-<stack>` in
  each `compose.yaml` and the other references of BR-1 updated, and the line `my-dockers/*/data/` added to
  `custom/.gitignore` with the old line `my-docker/*/data/` kept (it still guards what a stopped stack leaves). A
  stack that BR-8 stops before its old project stops stays out of this commit, in `my-docker/`.
- BR-3: The carry, in the checkout of `custom/`: the copy of main made again
  (`bash scripts/aiwp-cmds.sh custom-main`); the old project stopped (stop only, never down or rm); each derived
  volume copied into `my-dockers-<stack>_<volume>`, created before any start with the labels compose expects
  (`com.docker.compose.project=my-dockers-<stack>`, `com.docker.compose.volume=<volume>`), owners and modes kept, then
  checked equal (the same files, bytes, owners and modes); then every file git does not track in
  `custom/my-docker/<stack>/` (`.env`, `data/`, any other) moved to `custom/my-dockers/<stack>/`.
- BR-4: An active stack: its images pulled, then started by `/my-docker`; a failed pull starts it with the local
  images, the failure named in the Execution block. A stack that was stopped stays stopped.
- BR-5: The proof: `bash scripts/my-docker.sh status` shows each active stack `up` in `my-dockers-<stack>`, and
  `docker volume ls` still lists every old volume. The Execution block records each stack as carried, started, or
  stopped with its reason.
- BR-6: No promotion: the request ends with the fix commit on its work branch, taken into `developer` of `custom/` by
  the person's merge; `/promote main custom` carries it to `main` later, run by the person.
- BR-7: Nothing of the person's data is deleted: no old volume, container, network or image (never `docker volume rm`,
  `docker rm`, `docker compose down`, `docker network rm`, `docker image rm` or a prune), no `.env` or `data/` file;
  the folder `custom/my-docker/` goes only when empty. Nothing is overwritten: a target that already exists in
  `custom/my-dockers/<stack>/`, or a volume `my-dockers-<stack>_<volume>` holding content this request did not carry,
  stops that stack (BR-8).
- BR-8: A stack whose data cannot be carried stops the fix for that stack, with the reason, and the other stacks go on:
  a volume driver other than `local`, too little free disk for the copy, a copy that differs, a stack in both folders,
  a volume another project uses, a target of BR-7. Each is checked before the stack's old project stops when it can be.
  Found after the stop: its old containers started again if they ran, its files kept in, or moved back to,
  `custom/my-docker/<stack>/`, and the partial new volume kept and named in the Execution block.

## 4. Acceptance criteria

- AC-1: Given the inventory, then the Execution block lists, per stack, whether it was active or stopped, its derived
  volumes, the references found, and the result of each check of BR-8 run before the stop.
- AC-2: Given the work branch, then it holds one fix commit in which git shows each file of `my-docker/` renamed into
  `my-dockers/`, each carried stack's `compose.yaml` holds `name: my-dockers-<stack>`, `custom/.gitignore` holds both
  `my-docker/*/data/` and `my-dockers/*/data/`, and no reference of BR-1 to the old folder or project is left but that
  old line, the volumes with their own `name:` or `external: true`, and the stacks BR-8 kept out.
- AC-3: Given a derived volume `my-docker-<stack>_<volume>` of a carried stack, then `my-dockers-<stack>_<volume>`
  exists with the labels of BR-3, a comparison of both lists no difference in files, bytes, owners or modes, and the
  old volume still exists, unchanged.
- AC-4: Given a carried stack, then every file git did not track in `custom/my-docker/<stack>/` is in
  `custom/my-dockers/<stack>/` with the same content, and no file that existed there before was replaced.
- AC-5: Given a stack active before the fix, then `bash scripts/my-docker.sh status` shows it `up` as
  `my-dockers-<stack>`, and its old containers are stopped and still listed by `docker ps -a`; given a stack stopped
  before the fix, then it is still stopped.
- AC-6: Given a stack BR-8 stops, then the Execution block names it with its reason, its old containers run again if
  they ran, its files are in `custom/my-docker/<stack>/`, its partial new volume, if any, is kept and named, and the
  other stacks are carried.
- AC-7: Given the end of the request, then `main` of `custom/` has not moved, and no volume, container, network,
  image, `.env` or `data/` file that existed before is gone.

## 7. Out of scope

- Deleting the old volumes, containers, networks or images, or the old line of `custom/.gitignore`: their cleanup is
  the person's, after the fix.
- The volumes with their own `name:` or `external: true`; the stacks of `projects/`, of `docker/` and of the local
  tools.
- Promoting `custom/`, and renaming the skill `/my-docker` or the scripts `my-docker.sh` and `my-docker.py`.

## Authorizations

- Authorized: stopping the containers of each old project `my-docker-<stack>` (stop only), creating and filling the
  volumes `my-dockers-<stack>_<volume>`, pulling the images of the active stacks, moving the files git does not track
  from `custom/my-docker/<stack>/` to `custom/my-dockers/<stack>/`, and starting the stacks again. Reason: the person
  ran `aiwp docker-fix` to move the stacks.

## 11. Steps and effort

### step1: the stacks carried to custom/my-dockers/

Why: one fix of the person's data, each stack checked on its own. Covers: BR-1 to BR-8, AC-1 to AC-7.
