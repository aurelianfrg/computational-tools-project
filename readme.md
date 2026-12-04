## Python environment setup

Use a virtual environment to ensure compatibility. 

> On vscode, venv creation can be automated by using the Python Environments extension and running the Create Env command from F1 menu.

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

## 1. Load datasets 
Some of the datasets are too large to be stored on GitHub. Therefore, we load those datasets locally by running the scripts present in /data_download folder. After running all scripts, new files should appear in the /data folder.

## 2. Preprocessing 

**water_quality_loading** : a script for translating the columns of the water quality datasets to english. Run this script to load the data in your current notebook.

**measures_types_extraction** and **water_quality_sampling** : scripts used for initial water quality dataset analysis and creating smaller samples that can be stored on github.

## 3. Frequent items - core component 1
Codes for frequent item sets creation and analysis is stored in the /frequent_items folder. 

1) **build_baskets** : this is the first scipt that should be executed. It loads the water quality datasets using the **water_quality_loading** script and builds baskets to be used later. One basket corresponds to one sample but the samples taken into consideration are filtered to include only those, where at least one parameter exceeded the norm. This script also parses the *limits* columns to make it possible to compare the measured parameter value with the defined limit. 
Returns : **baskets.json** stored in frequent_items/outputs.

2) **apriori_algorithm**: loads baskets created by the previous script and implements the apriori algorithm to find frequent item sets, along with the association rules. Returns : saves 2 csv files **frequent_itemsets** and **association_rules** in frequent_items/outputs

3) **frequent_items_analysis** : the main notebook for analysing the results. It groups items
into categories (bacteria, pesticides, minerals, ...), plots supports, lift and confidence,
maps itemsets by department, and examines PFAS exceedances against Seveso industrial facilities.


## 4. Clustering - core component 2
 TO DO 

## 5. Predictions - core component 3

Initial exploration work was done in the [exploration notebook](predictions/exploration.ipynb) and consisted of monthly water quality compliance prediction model based on weather data. It turned out to be unsuccesful and does not appear in the final report.

Main work is in [town profiling notebook](predictions/town_profiling.ipynb) and consists of predicting town profiles' labels obtained in the clustering part. Default labels used are the ones stored in output CSV at the end of the [clustering notebook](clustering/clustering.ipynb).