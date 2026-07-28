# build parameters using helper class
from oceantracker.main import OceanTracker
import scipy
from oceantracker.util.json_util import write_JSON
import json
import netCDF4 as nc

## Modelling set up
hindcastDir = r'/hpcfreenas/hindcast/NZ_region/OceanNumNZ-2022-06-20/final_version/'
hindcastMask = 'NZ*.nc'
outputDir = r'/hpcfreenas/kyleh'
outputFileBase = 'charybdis_dispersal_v8'

# Computation parameters
#nProcessors = 20

# Physical parameters
#vertDispersionCoefficient = 0.001
#horzDispersionCoefficient = 0.1
timeStep = 60 * 15              # 15 minutes

# Biological parameters
startDay = 28                   # day of the month larval release starts
startMonth = 10                 # Month larval release starts
#releaseStartDate = '2015-09-01T00:00:00' # beginning of spawning season for scallops
#releaseEndDate = '2016-03-30T00:00:00'
duration =  5*30*24*3600        # season length 
#durationDays = 4 * 7            # Maximum PLD for charybdis: 4 weeks
releaseInterval = 5 * 24 * 3600 # once per five days
pulseSize = 50
minAge = 3 * 7 * 24 * 3600      # minimum competency
maxAge = 4 * 7 * 24 * 3600      # 4 weeks for charybdis
resuspensionThreshold = 0.0     # Charybdis larvae can swim, so could resuspend on their own

# Release Locations
x0 = [[-35.27076, 174.10454],   # Bay of Islands - 1039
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

# Settlement habitat (hard substrate under 30m)
with open(r'/home/benk/kyle_Dir/substrate_hard_shallow_V1.json') as f:
            hard_substrate = json.load(f)
polygon_list= list()
for feature in hard_substrate['features']:
        polygon_coords = feature['geometry']['coordinates'][0][0]
        new_poly = dict(points= polygon_coords, user_polygonID=feature['attributes']['FID'])
        polygon_list.append(new_poly)
settlement_polygons = polygon_list

## Model selection ##
ot = OceanTracker()

## Add reader for oceanographic data ##
if __name__ == '__main__':

## Set basic settings ##
        ot.settings(output_file_base = outputFileBase,
             root_output_dir = outputDir,
             add_date_to_run_output_dir = True,
            # Run parameters
            backtracking = False,
            time_step = timeStep,
            # Register outputs
            screen_output_time_interval = 3600 * 24, # Only print a line on screen once a day
            write_tracks = False,
            NUMBA_cache_code = False,
            debug = True,
            )

        ## Add reader for oceanographic data ##
        ot.add_class('reader',
            input_dir = hindcastDir,  # folder to search for hindcast files
            file_mask = hindcastMask, # hindcast netcdf file
            )

        #ot.add_class('nested_readers',
        #     #class_name = "oceantracker.reader.schism_reader.SCHISMreaderNCDF",
        #     input_dir = nestedHindcastDir,
        #     file_mask = nestedHindcastMask,
        #     hgrid_file_name= nestedHGridPath,
        #     EPSG_code = 2193,
        #    )

        ## Create parallel runs on years ##

        for nYear, year in enumerate(range(2012, 2021 + 1)):  
        # release_locations
        t0 = datetime(year,startMonth,startDay,)              # release start date - can change start day of the month
        for n, x in enumerate(x0):
                t = t0.isoformat()
                #print(nYear, year, 10, startDay, t)
                ot.add_class('release_groups', 
                    name = f'P{n:02d}',                        # user must provide a name for group first
            class_name = 'oceantracker.release_groups.point_release.PointRelease',
                    points = [x],                              # must be an N by 2 or 3 or list, convertible to a numpy array
                    release_interval = releaseInterval,        # seconds between releasing particles 
                    pulse_size = pulseSize,                    # number of particles released each release_interval
                    start = t,
                    max_age = maxAge,
                    duration = duration,            
                    case = nYear
                    ) 
        
        #for n,releasePolygon in enumerate(release_polygons):
         #       ot.add_class('release_groups', name = f'release_bed_{n}',
         #               class_name = 'oceantracker.release_groups.polygon_release.PolygonRelease',  # use a polygon release
         #               points = releasePolygon['points'],  # must be an N by 2 or 3 or list, convertible to a numpy array
         #               pulse_size = pulseSize,  # number of particles released each release_interval
         #               max_cycles_to_find_release_points = 100,
         #               start = releaseStartDate,
         #               end = releaseEndDate,
         #               max_age = maxAge,
         #               release_interval = releaseInterval,
         #               z_min = -10,
         #               z_max = -0.1,
         #               user_release_group_name=f'release_bed{n}',
         #               )

        # alter default re-suspension class's default settings
        ot.add_class('resuspension',
              critical_friction_velocity=resuspensionThreshold)  # only re-suspend particles if friction vel. exceeds this value

        #ot.add_class('velocity_modifiers',
        #         class_name = 'diel_vertical_migration.DielVerticalMigration',
        #         vertical_swimming_speed =1.05, # mm per seconds (average bwn 0.5 and 1.6)
        #         vertical_position_daytime = -10.0,
        #         vertical_position_nighttime = -0.1,
        #         start = 3 * 24 * 3600,
        #         )
        
        ot.add_class('trajectory_modifiers',
                 class_name = 'settle_in_polygon_new.SettleInPolygonNew',
                 polygon_list = settlement_polygons,
                 beginning_competency = minAge,
                 probability_of_settlement = 1,
                 )

        #ot.add_class('particle_statistics', name='Connectivity_matrix',
        #         class_name='oceantracker.particle_statistics.polygon_statistics.PolygonStats2D_ageBased',
        #         start= '2015-09-01T00:00:00',
        #         end='2016-04-30T00:00:00',
        #         polygon_list=settlement_polygons,
        #         min_age_to_bin = 3*7*24*3600,
        #         max_age_to_bin = maxAge,
        #         update_interval= 24*3600,
        #          )

        ot.add_class('particle_statistics',
                class_name='oceantracker.particle_statistics.gridded_statistics2D.GriddedStats2D_ageBased',
                grid_size=[500, 500],                   # Meters
                # grid_center = [174.5607142333489, -36.03029054046232],
                grid_span = [500000., 500000.],         # Meters
                min_age_to_bin = minAge,
                max_age_to_bin = maxAge,
                update_interval= 1 * 3600, # hourly update
                )

        ## Print parameters to check run ##
        #print(ot.params)

                ## Run oceantracker ##
        # as helper "ot" has set params above, simply run it
        case_info_file_name = ot.run()
        print('case file name=', case_info_file_name)