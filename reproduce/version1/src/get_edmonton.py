from net import *
def edmonton():
 url='https://data.edmonton.ca/resource/q7ua-agfg.csv'
 return get('ca/ed.csv',url,{'$select':'row_id,date_created,request_status,service_description,neighbourhood,nbhd_latitude,nbhd_longitude', '$where':"service_description in ('Nuisance Odour Complaints','Odour Complaint All Other','Odour Concern - Warm Transfer')",'$limit':50000},check=tabcheck,timeout=200)
if __name__=='__main__':print(edmonton().stat().st_size)
