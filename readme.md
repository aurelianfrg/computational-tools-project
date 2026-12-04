## Python environment setup

Use a virtual environment to ensure compatibility. 


```bash
python -m venv .venv
.venv\Scripts\activate.bat (Windows)
source .venv/bin/activate (Linux)
pip install -r requirements.txt
```

## Description of the Data Provided

> Translation of the description from the [Data Provider](https://www.data.gouv.fr/datasets/resultats-du-controle-sanitaire-de-leau-distribuee-commune-par-commune) 

The data provided is extracted from the national SISE-Water Supply database.

It corresponds to water samples analyzed as part of the Regional Health Agencies' (ARS) health monitoring program, or associated supplementary or re-monitoring tests on distribution units, or on facilities located directly upstream (treatment, transport, or production facilities, or in some cases, water intakes). These analysis results are considered representative of the quality of the water distributed to consumers on each distribution network.

The data concerns "complete" samples (validated by the ARS) taken since January 1, 2016, with monthly updates for the current year and annual updates for previous years. It is available for each water distribution network or unit (UDI). UDIs may encompass water distribution networks in all or part of one or more municipalities, depending on the local situation.

**The dataset consists of three types of files. The link between the sampling file (PLV) and the analysis results file (RESULT) is established via the sampling code (field ‘referenceprel’). The UDI_COM file details the link between UDIs and municipalities and allows access to results by municipality; it is linked to the PLV file via the field ‘cdreseau’, corresponding to the SISE-Eaux code of the distribution unit.**

Note that, in this dataset, all analysis results are reported to the relevant distribution unit; however, the samples may have actually been taken upstream of the distribution network, at a water treatment, production, and transport (TTP) facility, or even at a water resource or intake (CAP) facility. Indeed, depending on the parameters involved and the local water production configuration (presence of treatment, its characteristics, etc.), samples taken as part of health monitoring along the production chain (from the source to the tap) may or may not be accurately extrapolated to the quality of the water supplied to the consumer. This assessment is carried out locally by each Regional Health Agency (ARS).

If the sample is taken from another facility, certain additional fields in the PLV file provide information about that facility: ‘cdreseauamont’ (upstream facility code), ‘nomreseauamont’ (upstream facility name), ‘pourcentdebit’ (percentage of flow from the upstream facility: indicates whether the upstream facility supplies this UDI exclusively or partially). When samples were actually taken from the UDI in question, these fields are empty.

## Comments on data exploitabiility

Data files are too big to be used in this state but the might be made significantly smaller by normalizing the information (each anaysis measure row has 2 text descriptions).

We could also exploit the analysis output without looking at each individual measure. DIS_PLV files contain booleans such as bacteriological and chemical conformity to regulations / standards (4 booleans for each analysis). For example, in 2025 there are 12 000 000 measure rows but the results are condensed into only 400 000 pass / not pass rows, so this is definetely a starting point.

# Instructions for the code
Here is a brief step by step guide through the elements of the code

## 1. Load datasets - data_download/ 
Some of the datasets are too large to be stored on GitHub. Therefore, we load those datasets locally by running the scripts present in /data_download folder. After running all scripts, new files should appear in the /data folder.

## 2. Data exploration - notebooks/ and visualization/ 

In the first part of the project we downloaded the data samples, then the whole datasets and analyzed the available columns and possibilities. Codes related to initial data analysis are in notebooks/ and visualization/ folders. 

1. **[notebooks/initial_data_analysis_full_2025_set.ipynb](notebooks/initial_data_analysis_full_2025_set.ipynb)** : analysis of available columns and initial translation to English (later implemented in the preprocessing pipeline), checking for datasets statistics, initial plots, brain storming about subsequent parts. 

2. **[notebooks/data_analysis_report.ipynb](notebooks/data_analysis_report.ipynb)** : separate notebook to create specific plots to be put on the final report.

3. **[visualization/rainfall_stations_visualization.py](visualization/rainfall_stations_visualization.py)** : file for exploring the plotting possibilities using interactive maps




## 3. Preprocessing - preprocessing/

**[water_quality_loading.py](preprocessing/water_quality_loading.py)** : a script for translating the columns of the water quality datasets to english. Run this script to load the data in your current notebook.

**[measure_types_extraction.py](preprocessing/measures_types_extraction.py)** and **[water_quality_sampling.py](preprocessing/water_quality_sampling.py)** : scripts used for initial water quality dataset analysis and creating smaller samples that can be stored on github. (not used after that)

## 4. Frequent items (core component 1) - frequent_items/
Codes for frequent item sets creation and analysis are stored in the /frequent_items folder. 

1) **[build_baskets.py](frequent_items/build_baskets.py)** : this is the first scipt that should be executed. It loads the water quality datasets using the **water_quality_loading** script and builds baskets to be used later. One basket corresponds to one sample but the samples taken into consideration are filtered to include only those, where at least one parameter exceeded the norm. This script also parses the *limits* columns to make it possible to compare the measured parameter value with the defined limit. 
Returns : **baskets.json** stored in frequent_items/outputs.

2) **[apriori_algorithm.py](frequent_items/apriori_algorithm.py)**: loads baskets created by the previous script and implements the apriori algorithm to find frequent item sets, along with the association rules. Returns : saves 2 csv files **frequent_itemsets.csv** and **association_rules.csv** in frequent_items/outputs

3) **[frequent_items_analysis.ipynb](frequent_items/frequent_items_analysis.ipynb)** : the main notebook for analysing the results. It groups items
into categories (bacteria, pesticides, minerals, ...), plots supports, lift and confidence,
maps itemsets by department, and examines PFAS exceedances against Seveso industrial facilities.


## 5. Clustering (core component 2) - clustering/
1. **[build_top20_townn_dataset.py](clustering/build_top20_town_dataset.py)** :
script to aggregate the water quality dataset into per-town statistics before running clustering algorithms. Creates **clustering/outputs/town_metrics_top20_2025.csv** (was redone after table exploration in the notebook below to include only 20 top parameters)

2. **[clustering_exploration.ipynb](clustering/clustering_exploration.ipynb)** : Notebook used to analyze the aggregated dataset and evaluate which parameters are suitable for clustering. The analysis showed that the full table has many missing values, so we restricted it to the 20 most widely measured parameters.
Creates : **clustering/outputs/water_parameters_summary_2025.xlsx**

3. **[clustering.ipynb](clustering/clustering.ipynb)** : Main clustering file, loads the aggregated dataset (outputs/town_metrics_top20_2025.csv) and builds clustering algorithms, which are then evaluated and interpreted.



## 6. Predictions (core component 3) - predictions/

1. **[exploration.ipynb](predictions/exploration.ipynb)** : 
    Initial exploration work was done in the exploration notebook and consisted of monthly water quality compliance prediction model based on weather data. It turned out to be unsuccesful and does not appear in the final report.

2. **[town_profiling.ipynb](predictions/town_profiling.ipynb)**

    Main work is in town profiling notebook and consists of predicting town profiles' labels obtained in the clustering part. Default labels used are the ones stored in output CSV at the end of the [clustering notebook](clustering/clustering.ipynb).