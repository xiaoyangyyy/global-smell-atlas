"""Execute stages from this directory. Each step uses local caches if they exist.
No scheduled jobs, login or publication. Input snapshots and rights can change."""
from pathlib import Path
import sys,argparse,subprocess,shlex
BASE=Path(__file__).resolve().parent
# All output below this directory, leaving the original distribution untouched.
FETCH="""get_context
get_cmu
get_nyc
get_canada
get_edmonton
get_saopaulo
get_sp_alternates
get_nsw
get_japan
get_kr
get_geograph
get_reviews
get_tri
get_eokg"""
TRANSFORM="""screen_toronto
build_government
build_citizen
screen_sp_xlsx
build_saopaulo final
build_nsw
build_japan
build_kr
build_tw_publications
build_cn
screen_geograph
build_geograph
screen_reviews
check_duplicates
build_reviews
build_reviews assemble
apply_review_checks
build_history"""
CONTEXT="""get_weather
add_weather"""
RELEASE="""build_weather
build_tri
baseline
pittsburgh
balanced
dictionaries
review_categories
build_grid
grid_gis
merge
build_gis
build_field
sources
supplements
inventory
validate_main
final_checks"""
STEPS={'download':FETCH,'transform':TRANSFORM,'stations':CONTEXT,'export':RELEASE}
def main():
 parser=argparse.ArgumentParser(description='Global Smell Atlas dataset build')
 parser.add_argument('stages',nargs='+',choices=list(STEPS))
 parser.add_argument('--plan',action='store_true',help='Print the selected stages only')
 args=parser.parse_args()
 for stage in args.stages:
  for row in STEPS[stage].splitlines():
   k,*rest=shlex.split(row)
   task='src/'+k+'.py'
   if not (BASE/task).is_file():raise FileNotFoundError(task)
   print('python',task,*rest,flush=True)
   if not args.plan:subprocess.run([sys.executable,'-X','utf8',task,*rest],cwd=BASE,check=True)
if __name__=='__main__':main()
