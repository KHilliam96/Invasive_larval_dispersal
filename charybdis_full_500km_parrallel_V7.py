import numpy as np
import json

from oceantracker.main import OceanTracker
from plot_oceantracker import plot_statistics, plot_tracks
from read_oceantracker.python import load_output_files
from oceantracker.util import json_util, cord_transforms 
from os import path
import argparse
from datetime import datetime, timedelta
from oceantracker.util.cord_transforms import WGS84_to_NZTM

import platform


hostname = platform.node()
print("Hostname:", hostname)

if __name__ == '__main__':


    # biological settings
    pulse_size = 5          # 50,000  
    # start_month = 10            # October
    duration =  5*30*24*3600    # season length 
    max_age = 4*7*24*3600       # weeks for PLD - 28 days

    # competency window
    minAgeToBin = 3 * 7 * 24 * 3600 # 3 weeks 
    maxAgeToBin = max_age

    # run settings
    start_day = 28                # day of the month larval release starts
    start_month = 10
    release_interval = 5*24*3600  # seconds between releasing particles - every 5 days
    output_name = 'charybdis_full_500km_2012_2021_V7' # name for the output files

    # release_locations
    x0 = [[-35.27076, 174.10454], # Bay of Islands - 1039
         [-35.82864, 174.48577], # Whangarei - 617
         [-36.83625, 174.78007], # Auckland - 28
         [-36.26189, 175.39121], # Tryphena Harbour GBI - 1131
         [-36.77519, 175.47385], # Coromandel - 1720
         [-36.60053, 175.77289], # Great Mercury Island - 1108
         [-37.65516, 176.17783], # Tauranga - 560
         [-38.68000, 178.01400], # Gisborne - 167
         [-39.05710, 174.04109], # Taranaki - 381 
         [-39.47149, 176.91264], # Napier - 373
         [-41.27235, 174.83900], # Wellington - 609
         [-41.14668, 173.85736], # Marlborough Sounds - 1158 = might have to tweak this one 
         [-41.25759, 173.27195], # Nelson - 378
         [-41.26331, 174.02158], # Picton - 423
         [-41.27549, 173.76990], # Havelock - 194
         [-43.61146, 172.71692], # Lyttelton - 316
         [-44.38661, 171.26325], # Timaru - 567
         [-44.54204, 167.79224], # Milford Sound - 1042 = ERROR
         [-45.88077, 170.52268], # Dunedin (Port Chalmers) - 137
         [-46.59581, 168.34934], # Bluff - 54
         [-46.97323, 168.12928]  # Stewart Island - 1711 
         
         ]

     # convert to NZTM as (lon, lat)
    x0 = WGS84_to_NZTM(np.flip(np.asarray(x0), axis = 1))


    hostname = platform.node()
    print("Hostname:", hostname)
    # HPC
    root_input_dir = f'/hpcfreenas/hindcast/NZ_region/OceanNumNZ-2022-06-20/final_version/' # folder to search for hindcast files, sub-dirs will, by default, also be searched
    root_output_dir = '/hpcfreenas/kyleh'

    # habitat polygons
    # import json file of polygons from GIS, open with open ('c/')
    with open(f'/home/benk/kyle_Dir/substrate_hard_shallow_V1.json', 'r') as file:
        polygon = json.load(file)


    polygon_list = list()
    for feature in polygon['features']:
        polygon_coords = feature['geometry']['rings'][0]
        new_poly = dict(points=polygon_coords, user_polygonID=feature['attributes']['FID'])
        polygon_list.append(new_poly)


    # setup
    ot = OceanTracker()


    # ot.settings method use to set basic settings
    ot.settings(output_file_base = output_name,     # name used as base for output files
                root_output_dir = root_output_dir,  # output is put in dir   'root_output_dir'\\'output_file_base'
                time_step = 15*60.,                 # 15 min time step as seconds
                write_tracks = False,
                )
     

    # ot.set_class, sets parameters for a named class
    ot.add_class('reader',
                 input_dir = root_input_dir,   # folder to search for hindcast files, sub-dirs will, by default, also be searched
                 file_mask = 'NZ*.nc')         # hindcast file mask

    ot.add_class('particle_statistics',
                 class_name = 'oceantracker.particle_statistics.gridded_statistics.GriddedStats2D_ageBased',
                 name = f'heat_maps',                   # user must provide a name for group first
                 release_group_centered_grids = True,
                 update_interval = 3600.,          # seconds between counts - 1 hour
                 grid_size = [500, 500],
                 grid_span = [500000., 500000.],        # meters around release point
                #  age_bin_size = 7*24*3600.,           # bin size in seconds - currently in weeks
                 age_bin_size = max_age,                # bin size in seconds - currently in weeks
                 min_age_to_bin = minAgeToBin,          # only count particles older than this
                 max_age_to_bin = maxAgeToBin,          # only count particles younger than this
                 )
    
    # Settle particles in habitat polygons
    ot.add_class('trajectory_modifiers',
                class_name = 'SettleInPolygon',
                polygon_list = polygon_list,  # Pass the full polygon list here
                probability_of_settlement = 1,
                settlement_duration = 100*24*3600,
                beginning_competency = minAgeToBin)
    
    # polygon statistics can generate connectivity matrix
    

    for n_year, year in enumerate(range(2012, 2021 + 1)):  
        # add  release locations            (ie locations where particles are released at the same times and locations)
        # note : can add multiple release groups
        # release_locations
        t0 = datetime(year,start_month,start_day,)              # release start date - can change start day of the month
        for n, x in enumerate(x0):
                t = t0.isoformat()
                #print(n_year, year, 10, start_day, t)
                ot.add_class('release_groups', 
                    name = f'P{n:02d}',                         # user must provide a name for group first
            class_name = 'oceantracker.release_groups.point_release.PointRelease',
                    points = [x],                               # must be an N by 2 or 3 or list, convertible to a numpy array
                    release_interval = release_interval,        # seconds between releasing particles - in weeks currently
                    pulse_size = pulse_size,                    # number of particles released each release_interval
                    start = t,
                    max_age = max_age,
                    duration = duration,            # can specify the centre of boundary box for statistics in here for each release group (port)
                    case = n_year
                    )                        



    # run oceantracker
    case_info_file_name = ot.run()



