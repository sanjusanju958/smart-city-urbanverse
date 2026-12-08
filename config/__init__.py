"""
UrbanVerse Config Package
Initializes PyMySQL as a fallback MySQLdb driver if installed.
"""

try:
    import pymysql
    pymysql.install_as_MySQLdb()
except ImportError:
    pass

