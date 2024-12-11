#Distance-based clustering code, based a a shapefile of points
#  Simone Stevenson & Eric Treml
# 2022-2023

## Library
library(sp)
library(sf)
library(rgdal)
library(tidyverse)

## Parameters
project_directory <- "C:/Users/KyleH/OneDrive - Cawthron/PhD/Chapters/Chapter 3 - Larval Dispersal/Data/3_nonCodeWIP"
setwd(project_directory)

# Shapefile of points to cluster
myPoints <- "C:/Users/KyleH/OneDrive - Cawthron/PhD/Chapters/Chapter 3 - Larval Dispersal/Data/3_nonCodeWIP/substrate_hard_shallow_1000m.shp"
OutNamePre<-'sub_hard_1000m'
myDist<-15 #km


today <- Sys.Date()

# Function to cluster an sf points object into groups of roughly the
# same size based on their distance from each other
#' @param points - an sf points object representing edited habitat points in the
#' water
#' @param distance - numeric value specifying distance (in metres) within all points
#' should be in the same cluster
#' @return an sf points object where points are identified in groups
#' Got method from here: https://gis.stackexchange.com/questions/64392/finding-clusters-of-points-based-distance-rule-using-r

cluster_planning_units <- function(points, distance) {

  require(sp)
  require(rgdal)

  # Convert sf points back to sp object

  xy <- as(points, Class = "Spatial")

  # Perform hierarchical clustering

  clusters <- hclust(dist(data.frame(rownames=rownames(xy@data), x=coordinates(xy)[,1],
                                     y=coordinates(xy)[,2])), method="complete")

  # Cut clusters by specified  distance in metres
  clusters_threshold <- cutree(clusters, h = distance)

  # Join results to points
  xy@data <- data.frame(xy@data, Clust = clusters_threshold)

  # Plot results

  head(xy)

  final_clusters <- st_as_sf(xy)

  return(final_clusters)

}

#ReadData
habitat_points <- st_read(myPoints)

# Add an ID column
habitat_points <- tibble::rowid_to_column(habitat_points,"id")
head(habitat_points)

# Cluster planning units by distance
myDist.m<-myDist*1000 #to metres
planning_unit_points <- cluster_planning_units(habitat_points, myDist.m)

head(planning_unit_points)

plot(planning_unit_points)

planning_unit_points <- planning_unit_points %>%
  rename(pu_id = Clust)

length(unique(planning_unit_points$pu_id))

# Save the planning units so can open in GIS

st_write(planning_unit_points,
         project_directory,
         layer = paste(OutNamePre, myDist, "V1", sep = "_"),
         driver = "ESRI Shapefile")

#Cluster stats
maxPUs<-max(planning_unit_points$pu_id)
maxHabCells<-max(planning_unit_points$id)
meanCells<-mean(table(planning_unit_points$pu_id))
stdCells<-sd(table(planning_unit_points$pu_id))
maxPUs       # number of patches
maxHabCells  # cells of habitat
meanCells    # mean number of cells per patch
stdCells     # std in number of cells per patch
paste(OutNamePre,myDist, today, sep = "_")
