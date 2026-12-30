"""Keep the earlier release's extra statistics and context intact. They are not new observations."""
from common_world import *
def transfer():
 for subdir in ['context','history','field']:
  shutil.copytree(V1/subdir,OUT/subdir,dirs_exist_ok=True)
 for name in ['cn_case_references','geograph_attribution','mention_audit','nsw_notification_times','setting_codes','setting_decisions','sp156_archives','odor_taxonomy']:
  shutil.copyfile(V1/'metadata'/(name+'.csv'),M/(name+'.csv'))
 for f in sorted((V1/'statistics').glob('*.csv')):
  if not f.name.startswith(('pittsburgh_','baseline_verification','cmu_hourly','tw_','taipei_','japan_','korea_','citizen_months')):continue
  shutil.copyfile(f,S/f.name)
 links=M/'version1';links.mkdir(exist_ok=True)
 for name in ('validation.json','downloads.csv','sources.csv'):
  shutil.copyfile(V1/'metadata'/name,links/name)
 shutil.copyfile(V1/'METHODS.md',links/'original_methods.md')
 shutil.copyfile(V1/'SHA256SUMS.txt',links/'original_checksums.txt')
 shutil.copyfile('qa/overlap.json',M/'listing_overlap.json')
if __name__=='__main__':transfer()
